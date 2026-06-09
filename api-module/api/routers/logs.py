import csv
import math
from datetime import datetime, timedelta, timezone
from io import StringIO

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse

from api.utils.auth import get_usuario_actual
from api.schemas import LogsSearchResponse, RawLogResponse
from config import API_PREFIX, MONGO_COLLECTION_LOGS
from api.services.connect_mongo import ConexionMongo
from api.utils.log_serializers import normalize_log_schema, serialize_log

router = APIRouter(prefix=API_PREFIX, tags=["Logs"])

dal = ConexionMongo()
LOGS_COLLECTION = MONGO_COLLECTION_LOGS

ALLOWED_SEARCH_FIELDS = {"actor", "resource", "action"}
ALLOWED_TIME_RANGES = {
    "10m": 10,
    "30m": 30,
    "1h": 60,
    "6h": 360,
    "12h": 720,
    "24h": 1440,
    "3d": 4320,
    "7d": 10080,
}


def build_logs_query(
    search_field: str | None,
    search_value: str | None,
    time_range: str | None,
) -> tuple[dict, dict]:
    # Traduce los filtros del frontend a una consulta Mongo reutilizable.
    query: dict = {}
    applied_filters: dict = {}

    if time_range:
        if time_range not in ALLOWED_TIME_RANGES:
            raise HTTPException(
                status_code=400,
                detail=f"time_range inválido. Valores permitidos: {', '.join(ALLOWED_TIME_RANGES.keys())}"
            )

        minutes = ALLOWED_TIME_RANGES[time_range]
        from_dt = datetime.now(timezone.utc) - timedelta(minutes=minutes)
        query["timestamp"] = {"$gte": from_dt}
        applied_filters["time_range"] = time_range

    if search_value:
        if not search_field:
            raise HTTPException(
                status_code=400,
                detail="search_field es obligatorio cuando search_value está informado"
            )

        if search_field not in ALLOWED_SEARCH_FIELDS:
            raise HTTPException(
                status_code=400,
                detail=f"search_field inválido. Valores permitidos: {', '.join(ALLOWED_SEARCH_FIELDS)}"
            )

        escaped_value = search_value.strip()
        if escaped_value:
            if search_field == "actor":
                query["$or"] = [
                    {"actor.user.name": {"$regex": escaped_value, "$options": "i"}},
                    {"actor.user.display_name": {"$regex": escaped_value, "$options": "i"}},
                    {"actor.name": {"$regex": escaped_value, "$options": "i"}},
                    {"actor.display_name": {"$regex": escaped_value, "$options": "i"}},
                    {"actor.ip": {"$regex": escaped_value, "$options": "i"}},
                ]
            elif search_field == "resource":
                query["$or"] = [
                    {"resource.name": {"$regex": escaped_value, "$options": "i"}},
                    {"resource.type": {"$regex": escaped_value, "$options": "i"}},
                    {"resource.resource_type": {"$regex": escaped_value, "$options": "i"}},
                ]
            elif search_field == "action":
                query["$or"] = [
                    {"event.action": {"$regex": escaped_value, "$options": "i"}},
                    {"event.category": {"$regex": escaped_value, "$options": "i"}},
                ]

            applied_filters["search_field"] = search_field
            applied_filters["search_value"] = escaped_value

    return query, applied_filters


@router.get("/logs", response_model=LogsSearchResponse)
# Lista logs paginados aplicando busqueda y rango temporal.
def get_logs(
    page: int = Query(1, ge=1),
    limit: int = Query(25, ge=1, le=200),
    search_field: str | None = Query(None),
    search_value: str | None = Query(None),
    time_range: str | None = Query(None),
    usuario_actual: str = Depends(get_usuario_actual),
):
    db = dal.database
    collection = db[LOGS_COLLECTION]

    mongo_query, applied_filters = build_logs_query(
        search_field=search_field,
        search_value=search_value,
        time_range=time_range,
    )

    skip = (page - 1) * limit
    total = collection.count_documents(mongo_query)

    cursor = (
        collection
        .find(mongo_query)
        .sort("timestamp", -1)
        .skip(skip)
        .limit(limit)
    )

    items = [serialize_log(doc) for doc in cursor]
    total_pages = math.ceil(total / limit) if total > 0 else 0

    return LogsSearchResponse(
        page=page,
        limit=limit,
        total=total,
        total_pages=total_pages,
        filters={
            "page": page,
            "limit": limit,
            **applied_filters,
        },
        items=items,
    )


@router.get("/logs/export")
# Exporta los logs filtrados en CSV para analisis externo.
def export_logs(
    search_field: str | None = Query(None),
    search_value: str | None = Query(None),
    time_range: str | None = Query(None),
    usuario_actual: str = Depends(get_usuario_actual),
):
    db = dal.database
    collection = db[LOGS_COLLECTION]

    mongo_query, _ = build_logs_query(
        search_field=search_field,
        search_value=search_value,
        time_range=time_range,
    )

    cursor = collection.find(mongo_query).sort("timestamp", -1)

    output = StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "id",
        "timestamp",
        "ingested_at",
        "actor_name",
        "actor_display_name",
        "actor_ip",
        "event_code",
        "event_action",
        "event_severity",
        "event_category",
        "resource_type",
        "resource_name",
        "resource_id",
        "risk_score",
        "is_anomaly",
    ])

    for doc in cursor:
        serialized = normalize_log_schema(doc)

        actor = serialized.get("actor") or {}
        actor_user = actor.get("user") or {
            "id": actor.get("id"),
            "name": actor.get("name"),
            "display_name": actor.get("display_name"),
        }
        event = serialized.get("event") or {}
        resource = serialized.get("resource") or {}
        resource_type = resource.get("type") or resource.get("resource_type")
        analysis = serialized.get("analysis") or {}

        writer.writerow([
            serialized.get("_id"),
            serialized.get("timestamp"),
            serialized.get("ingested_at"),
            actor_user.get("name"),
            actor_user.get("display_name"),
            actor.get("ip"),
            event.get("code"),
            event.get("action"),
            event.get("severity"),
            event.get("category"),
            resource_type,
            resource.get("name"),
            resource.get("id"),
            analysis.get("risk_score"),
            analysis.get("is_anomaly"),
        ])

    output.seek(0)

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="logs_export.csv"'},
    )


@router.get("/logs/{log_id}", response_model=RawLogResponse)
# Recupera un log concreto con el documento original serializado.
def get_log_detail(
    log_id: str,
    usuario_actual: str = Depends(get_usuario_actual),
):
    db = dal.database
    collection = db[LOGS_COLLECTION]

    try:
        object_id = ObjectId(log_id)
    except InvalidId:
        raise HTTPException(status_code=400, detail="ID de log inválido")

    document = collection.find_one({"_id": object_id})

    if not document:
        raise HTTPException(status_code=404, detail="Log no encontrado")

    return RawLogResponse(data=normalize_log_schema(document))
