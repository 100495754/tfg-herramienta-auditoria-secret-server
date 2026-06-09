from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


class ContextualRiskEvaluator:
    """
    Evalúa riesgo contextual PAM usando la metadata del api_worker/api_cache

    Aporta riesgo adicional basado en:
    - carpeta crítica
    - secreto sin rotación automática
    - contraseña antigua
    - heartbeat fallido
    - usuario deshabilitado o bloqueado
    - permisos/roles elevados en grupos asociados a la carpeta
    """

    def evaluate(self, audit_log: dict[str, Any], context: dict[str, Any] | None) -> dict[str, Any]:
        """Calcula riesgo adicional usando contexto PAM enriquecido"""
        if not context:
            return {
                "risk_score": 0.0,
                "factors": [],
            }

        risk = 0.0
        factors: list[dict[str, Any]] = []

        secret = self._payload(context.get("secret_metadata"))
        user = self._payload(context.get("user"))
        folder = self._payload(context.get("folder"))

        # La carpeta puede venir desde metadata del secreto o desde api_cache
        folder_path = (
            folder.get("folderPath")
            or folder.get("folder_path")
            or secret.get("folderPath")
            or secret.get("folder_path")
            or ""
        )

        if self._is_critical_folder(folder_path):
            risk = max(risk, 0.75)
            factors.append({
                "id": "critical_folder",
                "severity": "high",
                "score": 0.75,
                "message": f"El secreto pertenece a una carpeta crítica: {folder_path}",
            })

        if self._bool_field(secret, "autoChangeEnabled", "auto_change_enabled") is False:
            risk = max(risk, 0.65)
            factors.append({
                "id": "autochange_disabled",
                "severity": "medium",
                "score": 0.65,
                "message": "El secreto no tiene rotación automática habilitada.",
            })

        stale_password = self._evaluate_stale_password(secret)
        if stale_password is not None:
            score, age_days = stale_password
            risk = max(risk, score)
            factors.append({
                "id": "stale_password",
                "severity": "high" if score >= 0.70 else "medium",
                "score": score,
                "message": f"La contraseña lleva {age_days} días sin rotar.",
                "details": {
                    "age_days": age_days,
                },
            })

        heartbeat = (
            secret.get("heartbeatStatus")
            or secret.get("heartbeat_status")
            or ""
        )

        # Heartbeat fallido indica que el secreto puede no estar bajo control
        if isinstance(heartbeat, str) and heartbeat.lower() in {"failed", "fail", "error"}:
            risk = max(risk, 0.80)
            factors.append({
                "id": "heartbeat_failed",
                "severity": "high",
                "score": 0.80,
                "message": f"El heartbeat del secreto está fallando: {heartbeat}.",
            })

        if user.get("enabled") is False:
            risk = max(risk, 0.90)
            factors.append({
                "id": "disabled_user_activity",
                "severity": "critical",
                "score": 0.90,
                "message": "Actividad detectada para un usuario deshabilitado.",
                "details": {
                    "user_id": user.get("id"),
                    "user_name": user.get("userName") or user.get("user_name"),
                },
            })

        if user.get("isLockedOut") is True or user.get("is_locked_out") is True:
            risk = max(risk, 0.85)
            factors.append({
                "id": "locked_user_activity",
                "severity": "high",
                "score": 0.85,
                "message": "Actividad detectada para un usuario bloqueado.",
                "details": {
                    "user_id": user.get("id"),
                    "user_name": user.get("userName") or user.get("user_name"),
                },
            })

        admin_group_factor = self._evaluate_admin_group_roles(context)
        if admin_group_factor is not None:
            risk = max(risk, admin_group_factor["score"])
            factors.append(admin_group_factor)

        return {
            "risk_score": min(risk, 1.0),
            "factors": factors,
        }

    def _payload(self, doc: dict[str, Any] | None) -> dict[str, Any]:
        """Extrae payload de api_cache o devuelve un dict vacio"""
        if not doc:
            return {}
        return doc.get("payload", doc)

    def _bool_field(self, data: dict[str, Any], *keys: str) -> bool | None:
        """Lee el primer campo booleano presente entre varias claves"""
        for key in keys:
            value = data.get(key)
            if isinstance(value, bool):
                return value
        return None

    def _is_critical_folder(self, folder_path: str) -> bool:
        """Detecta carpetas sensibles por palabras clave en la ruta"""
        normalized = folder_path.lower()

        keywords = [
            "prod",
            "produccion",
            "producción",
            "domain admin",
            "domain admins",
            "banca",
            "core",
            "privileged",
            "admin",
            "root",
        ]

        return any(keyword in normalized for keyword in keywords)

    def _evaluate_stale_password(
        self,
        secret: dict[str, Any],
        medium_days: int = 90,
        high_days: int = 180,
    ) -> tuple[float, int] | None:
        """Evalua si la contrasena del secreto lleva demasiado sin rotar"""
        raw = (
            secret.get("lastPasswordChangeDate")
            or secret.get("last_password_change_date")
        )

        if not raw:
            return None

        try:
            changed_at = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        except ValueError:
            return None

        age_days = (datetime.now(timezone.utc) - changed_at).days

        if age_days > high_days:
            return 0.70, age_days

        if age_days > medium_days:
            return 0.55, age_days

        return None

    def _evaluate_admin_group_roles(self, context: dict[str, Any]) -> dict[str, Any] | None:
        """Busca roles elevados en grupos asociados al secreto"""
        group_roles = context.get("group_roles", {})

        for group_id, roles in group_roles.items():
            for role_doc in roles:
                role = self._payload(role_doc)
                role_name = (
                    role.get("role_name")
                    or role.get("name")
                    or ""
                )

                if not isinstance(role_name, str):
                    continue

                if any(keyword in role_name.lower() for keyword in ("admin", "administrator", "owner")):
                    return {
                        "id": "admin_group_role",
                        "severity": "medium",
                        "score": 0.60,
                        "message": f"Un grupo asociado tiene rol elevado: {role_name}.",
                        "details": {
                            "group_id": group_id,
                            "role_name": role_name,
                        },
                    }

        return None
