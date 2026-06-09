from bson import ObjectId
from datetime import datetime, timezone


def to_iso(value):
    # Normaliza fechas para que JSON y frontend las reciban como texto.
    if value is None:
        return None

    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.isoformat()

    return value


def serialize_log(document: dict) -> dict:
    # Prepara un log para listados, cuidando ids y fechas.
    actor = document.get("actor") or {}
    actor_user = actor.get("user") or {
        "id": actor.get("id"),
        "name": actor.get("name"),
        "display_name": actor.get("display_name"),
    }
    resource = document.get("resource") or {}
    resource_type = resource.get("type") or resource.get("resource_type")

    return {
        "id": str(document.get("_id")),
        "timestamp": to_iso(document.get("timestamp")),
        "ingested_at": to_iso(document.get("ingested_at")),
        "actor": {
            **actor,
            "user": {
                **actor_user,
                "id": str(actor_user["id"]) if actor_user.get("id") is not None else None,
            },
        },
        "event": serialize_raw_document(document.get("event")),
        "resource": {
            **resource,
            "type": resource_type,
            "id": str(resource["id"]) if resource.get("id") is not None else None,
        },
        "analysis": serialize_raw_document(document.get("analysis")),
    }


def normalize_log_schema(document: dict) -> dict:
    # Mantiene el documento completo y rellena rutas canonicas usadas por la API
    serialized = serialize_raw_document(document)

    actor = serialized.get("actor") or {}
    actor_user = actor.get("user") or {
        "id": actor.get("id"),
        "name": actor.get("name"),
        "display_name": actor.get("display_name"),
    }
    actor["user"] = actor_user
    serialized["actor"] = actor

    resource = serialized.get("resource") or {}
    resource["type"] = resource.get("type") or resource.get("resource_type")
    serialized["resource"] = resource

    return serialized


def serialize_raw_document(value):
    # Recorre documentos completos y convierte tipos no serializables.
    if isinstance(value, dict):
        return {key: serialize_raw_document(val) for key, val in value.items()}

    if isinstance(value, list):
        return [serialize_raw_document(item) for item in value]

    if isinstance(value, ObjectId):
        return str(value)

    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.isoformat()

    return value
