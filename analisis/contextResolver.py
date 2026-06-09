from __future__ import annotations

import logging
from datetime import datetime, timezone, timedelta
from typing import Any

from workerClient import fetch_deep_dive
from config import CONTEXT_CACHE_TTL_MINUTES

logger = logging.getLogger(__name__)


class ContextResolver:
    """
    Resuelve contexto PAM para un evento de auditoría

    Prioridad:
    1. Leer api_cache en MongoDB
    2. Si falta secret_metadata o está obsoleto, llamar al api-worker /deep-dive/{secret_id}
    3. Devolver un contexto normalizado para que el evaluador contextual recalcule el riesgo
    """

    def __init__(self, mongo_db, cache_ttl_minutes: int = CONTEXT_CACHE_TTL_MINUTES):
        """Guarda acceso a Mongo y TTL para validar datos cacheados"""
        self.db = mongo_db
        self.cache_ttl = timedelta(minutes=cache_ttl_minutes)

    def resolve(self, audit_log: dict[str, Any]) -> dict[str, Any]:
        """Construye el contexto PAM asociado a un log concreto"""
        secret_id = self._extract_secret_id(audit_log)
        user_id = self._extract_int(audit_log, ["actor", "user", "id"])

        # Estructura comun que consumira el evaluador contextual
        context: dict[str, Any] = {
            "secret_metadata": None,
            "user": None,
            "folder": None,
            "template": None,
            "folder_permissions": [],
            "groups": {},
            "group_roles": {},
            "cache_status": {
                "used_deep_dive": False,
                "missing": [],
                "stale": [],
            },
        }

        if secret_id is not None and secret_id > 0:
            secret_doc = self._get_cache_doc("secret_metadata", secret_id)

            # Si falta o esta caducado, se consulta al api_worker
            if secret_doc is None:
                context["cache_status"]["missing"].append("secret_metadata")
                secret_doc = self._fetch_live_secret_metadata(secret_id, context)
            elif self._is_stale(secret_doc):
                context["cache_status"]["stale"].append("secret_metadata")
                refreshed = self._fetch_live_secret_metadata(secret_id, context)
                if refreshed is not None:
                    secret_doc = refreshed

            context["secret_metadata"] = secret_doc
        else:
            context["cache_status"]["missing"].append("secret_metadata")


        secret_payload = self._payload(context["secret_metadata"])

        folder_id = self._first_present_int(
            secret_payload,
            ["folderId", "folder_id"],
        )

        if folder_id is not None:
            context["folder"] = self._get_cache_doc("folder", folder_id)

            # Los permisos de carpeta permiten derivar grupos y roles asociados
            context["folder_permissions"] = list(
                self.db.api_cache.find(
                    {
                        "type": "folder_permission",
                        "$or": [
                            {"payload.folderId": folder_id},
                            {"payload.folder_id": folder_id},
                        ],
                    }
                )
            )

            self._load_permission_principals(context)

        template_id = self._first_present_int(
            secret_payload,
            ["secretTemplateId", "secret_template_id"],
        )

        if template_id is not None:
            context["template"] = self._get_cache_doc("template", template_id)

        for key in ["user", "secret_metadata", "folder"]:
            if context[key] is None and key not in context["cache_status"]["missing"]:
                context["cache_status"]["missing"].append(key)

        return context

    def _extract_secret_id(self, audit_log: dict) -> int | None:
        """
        Extrae un secret_id válido del log

        No todos los eventos de Delinea tienen como recurso un secreto
        Por ejemplo:
        - USER - LOGIN
        - USER - LOGOUT
        - GROUP changes
        - SYSTEM events

        En esos casos resource.id puede ser 0, None o un ID de usuario/grupo
        Nunca debemos hacer deep-dive sobre esos valores
        """
        resource = audit_log.get("resource", {}) or {}
        event = audit_log.get("event", {}) or {}

        raw_id = resource.get("id")

        try:
            secret_id = int(raw_id)
        except (TypeError, ValueError):
            return None

        if secret_id <= 0:
            return None

        resource_type = str(resource.get("type", "")).lower()
        event_action = str(event.get("action", "")).lower()
        event_category = str(event.get("category", "")).lower()
        resource_name = str(resource.get("name", "")).lower()

        secret_indicators = [
            "secret" in resource_type,
            "secret" in event_action,
            "secret" in event_category,
            "password" in event_action,
            "password" in resource_name,
        ]

        if not any(secret_indicators):
            return None

        return secret_id


    def _fetch_live_secret_metadata(
        self,
        secret_id: int,
        context: dict[str, Any],
    ) -> dict[str, Any] | None:
        """Pide deep-dive al api_worker cuando la cache no basta"""
        metadata = fetch_deep_dive(secret_id)

        if not metadata:
            logger.warning("No se pudo obtener deep-dive para secret_id=%s", secret_id)
            return None

        context["cache_status"]["used_deep_dive"] = True

        # Documento transitorio con la misma forma lógica que api_cache
        # El api-worker también lo habrá persistido en MongoDB
        return {
            "_id": f"secret_metadata:{secret_id}",
            "type": "secret_metadata",
            "delinea_id": secret_id,
            "payload": metadata,
            "source": "api_worker_live",
        }

    def _load_permission_principals(self, context: dict[str, Any]) -> None:
        """Carga grupos y roles derivados de los permisos de carpeta"""
        permissions = context.get("folder_permissions", [])

        # Primero se extraen los grupos, despues se cargan sus roles
        group_ids: set[int] = set()

        for permission_doc in permissions:
            payload = self._payload(permission_doc)
            group_id = self._first_present_int(payload, ["groupId", "group_id"])

            if group_id is not None:
                group_ids.add(group_id)

        for group_id in group_ids:
            group_doc = self._get_cache_doc("group", group_id)
            if group_doc:
                context["groups"][str(group_id)] = group_doc

            roles = list(
                self.db.api_cache.find(
                    {
                        "type": "group_role",
                        "payload.group_id": group_id,
                    }
                )
            )

            if roles:
                context["group_roles"][str(group_id)] = roles

    def _get_cache_doc(self, entity_type: str, delinea_id: int | str | None) -> dict[str, Any] | None:
        """Busca una entidad normalizada dentro de api_cache"""
        if delinea_id is None:
            return None

        cache_id = f"{entity_type}:{delinea_id}"

        return self.db.api_cache.find_one(
            {
                "$or": [
                    {"_id": cache_id},
                    {"type": entity_type, "delinea_id": int(delinea_id)},
                ]
            }
        )

    def _payload(self, doc: dict[str, Any] | None) -> dict[str, Any]:
        """Devuelve el payload interno o un dict vacio si no hay documento"""
        if not doc:
            return {}
        return doc.get("payload", doc)

    def _is_stale(self, doc: dict[str, Any]) -> bool:
        """Comprueba si un documento cacheado esta caducado"""
        synced_at = doc.get("synced_at")

        if synced_at is None:
            return True

        if isinstance(synced_at, str):
            try:
                synced_at = datetime.fromisoformat(synced_at.replace("Z", "+00:00"))
            except ValueError:
                return True

        if synced_at.tzinfo is None:
            synced_at = synced_at.replace(tzinfo=timezone.utc)

        return datetime.now(timezone.utc) - synced_at > self.cache_ttl

    def _extract_int(self, data: dict[str, Any], path: list[str]) -> int | None:
        """Extrae un entero siguiendo una ruta de claves anidadas"""
        current: Any = data

        for key in path:
            if not isinstance(current, dict):
                return None
            current = current.get(key)

        if current is None:
            return None

        try:
            return int(current)
        except (TypeError, ValueError):
            return None

    def _first_present_int(self, data: dict[str, Any], keys: list[str]) -> int | None:
        """Devuelve el primer entero disponible entre varias claves posibles"""
        for key in keys:
            value = data.get(key)
            if value is None:
                continue

            try:
                return int(value)
            except (TypeError, ValueError):
                continue

        return None
