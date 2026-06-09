from datetime import datetime, timezone

from fastapi import HTTPException

from api.schemas.deep_dive import DeepDiveFinding, DeepDiveResponse
from api.services.connect_mongo import ConexionMongo

_SEVERITY_WEIGHT = {"high": 0.4, "medium": 0.2, "low": 0.05}

_NO_DATA_MSG = (
    "No hay datos de deep-dive para este secreto. El análisis enriquecido "
    "se genera automáticamente cuando el motor de análisis detecta una anomalía."
)


class DeepDiveRepository:
    def __init__(self):
        # El deep-dive lee la cache enriquecida que mantiene api_worker.
        self.db = ConexionMongo().database
        self.collection = self.db["api_cache"]

    def get_secret_metadata(self, secret_id: int) -> dict | None:
        # Recupera la metadata base del secreto solicitado.
        doc = self.collection.find_one({"type": "secret_metadata", "delinea_id": secret_id})
        return doc.get("payload") if doc else None

    def get_by_type_and_id(self, doc_type: str, delinea_id: int) -> dict | None:
        # Busca cualquier entidad cacheada por tipo e id de Delinea.
        doc = self.collection.find_one({"type": doc_type, "delinea_id": delinea_id})
        return doc.get("payload") if doc else None

    def get_folder_permissions(self, folder_id: int) -> list[dict]:
        # Lista permisos directos asociados a la carpeta del secreto.
        cursor = self.collection.find(
            {"type": "folder_permission", "payload.folderId": folder_id}
        )
        return [doc["payload"] for doc in cursor]

    def get_group_roles(self, group_id: int) -> list[dict]:
        # Recupera roles de un grupo para valorar privilegios heredados.
        cursor = self.collection.find(
            {"type": "group_role", "payload.group_id": group_id}
        )
        return [doc["payload"] for doc in cursor]


class DeepDiveService:
    def __init__(self):
        # Mantiene el repositorio local al servicio para construir la respuesta.
        self.repository = DeepDiveRepository()

    def _analyze(
        self,
        metadata: dict,
        permissions: list[dict],
        users: dict[str, dict],
        groups: dict[str, dict],
        group_roles: dict[str, list[dict]],
    ) -> list[DeepDiveFinding]:
        # Aplica reglas simples sobre metadata, permisos y usuarios relacionados.
        findings: list[DeepDiveFinding] = []

        folder_id = metadata.get("folderId")
        if not folder_id:
            findings.append(DeepDiveFinding(
                type="orphan_secret",
                severity="medium",
                message="El secreto no está asignado a ninguna carpeta.",
            ))

        last_changed_raw = metadata.get("lastPasswordChangeDate")
        if last_changed_raw:
            try:
                last_changed = datetime.fromisoformat(
                    last_changed_raw.replace("Z", "+00:00")
                )
                age_days = (datetime.now(timezone.utc) - last_changed).days
                if age_days > 180:
                    findings.append(DeepDiveFinding(
                        type="stale_password",
                        severity="high",
                        message=f"La contraseña tiene {age_days} días sin rotar (>180 días).",
                        details={"age_days": age_days},
                    ))
                elif age_days > 90:
                    findings.append(DeepDiveFinding(
                        type="stale_password",
                        severity="medium",
                        message=f"La contraseña tiene {age_days} días sin rotar (>90 días).",
                        details={"age_days": age_days},
                    ))
            except (ValueError, TypeError):
                pass

        if not metadata.get("autoChangeEnabled", True):
            findings.append(DeepDiveFinding(
                type="auto_change_disabled",
                severity="low",
                message="El cambio automático de contraseña está deshabilitado.",
            ))

        heartbeat = metadata.get("heartbeatStatus", "")
        if heartbeat and heartbeat not in ("Success", "Disabled"):
            findings.append(DeepDiveFinding(
                type="heartbeat_failure",
                severity="medium",
                message=f"El heartbeat del secreto falló: {heartbeat}.",
                details={"heartbeat_status": heartbeat},
            ))

        if not metadata.get("active", True) and permissions:
            findings.append(DeepDiveFinding(
                type="inactive_secret_with_permissions",
                severity="low",
                message="El secreto está inactivo pero tiene permisos asignados.",
            ))

        for perm in permissions:
            user_id = perm.get("userId")
            if not user_id:
                continue
            user_payload = users.get(str(user_id))
            if not user_payload:
                continue

            if not user_payload.get("enabled", True):
                findings.append(DeepDiveFinding(
                    type="disabled_user_access",
                    severity="high",
                    message=(
                        f"El usuario '{user_payload.get('userName')}' está deshabilitado "
                        "pero tiene acceso al secreto."
                    ),
                    details={
                        "user_id": user_id,
                        "user_name": user_payload.get("userName"),
                    },
                ))

            if user_payload.get("isLockedOut", False):
                findings.append(DeepDiveFinding(
                    type="locked_user_access",
                    severity="high",
                    message=(
                        f"El usuario '{user_payload.get('userName')}' está bloqueado "
                        "pero tiene acceso al secreto."
                    ),
                    details={
                        "user_id": user_id,
                        "user_name": user_payload.get("userName"),
                    },
                ))

        for perm in permissions:
            group_id = perm.get("groupId")
            if not group_id:
                continue
            roles = group_roles.get(str(group_id), [])
            for role in roles:
                role_name = role.get("role_name", "")
                if any(
                    keyword in role_name.lower()
                    for keyword in ("administrator", "admin", "owner")
                ):
                    findings.append(DeepDiveFinding(
                        type="admin_group_access",
                        severity="medium",
                        message=(
                            f"El grupo '{perm.get('groupName')}' tiene el rol "
                            f"'{role_name}' con privilegios elevados."
                        ),
                        details={
                            "group_id": group_id,
                            "group_name": perm.get("groupName"),
                            "role_name": role_name,
                        },
                    ))

        return findings

    def run_deep_dive(self, secret_id: int) -> DeepDiveResponse:
        # Reune contexto del secreto y calcula hallazgos con un score resumido.
        metadata = self.repository.get_secret_metadata(secret_id)
        if metadata is None:
            raise HTTPException(status_code=404, detail=_NO_DATA_MSG)

        folder_id: int | None = metadata.get("folderId")
        template_id: int | None = metadata.get("secretTemplateId")

        folder = self.repository.get_by_type_and_id("folder", folder_id) if folder_id else None
        template = self.repository.get_by_type_and_id("template", template_id) if template_id else None

        permissions = self.repository.get_folder_permissions(folder_id) if folder_id else []

        user_ids = {p["userId"] for p in permissions if p.get("userId")}
        group_ids = {p["groupId"] for p in permissions if p.get("groupId")}

        users: dict[str, dict] = {}
        for uid in user_ids:
            payload = self.repository.get_by_type_and_id("user", uid)
            if payload:
                users[str(uid)] = payload

        groups: dict[str, dict] = {}
        group_roles: dict[str, list[dict]] = {}
        for gid in group_ids:
            payload = self.repository.get_by_type_and_id("group", gid)
            if payload:
                groups[str(gid)] = payload
            roles = self.repository.get_group_roles(gid)
            if roles:
                group_roles[str(gid)] = roles

        findings = self._analyze(metadata, permissions, users, groups, group_roles)

        risk_score = min(
            sum(_SEVERITY_WEIGHT.get(f.severity, 0) for f in findings),
            1.0,
        )

        return DeepDiveResponse(
            secret_id=secret_id,
            metadata=metadata,
            folder=folder,
            template=template,
            permissions=permissions,
            users=users,
            groups=groups,
            group_roles=group_roles,
            findings=findings,
            risk_score=risk_score,
        )
