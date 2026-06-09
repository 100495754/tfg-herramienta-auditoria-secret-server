import re
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException

from api.utils.datetime_utils import parse_date_param, to_iso_z


def build_logs_query(
    q: str | None = None,
    severity: int | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    last_days: int | None = None,
) -> tuple[dict, dict]:
    # Convierte filtros de consulta en un filtro Mongo seguro.
    if last_days is not None and (start_date is not None or end_date is not None):
        raise HTTPException(
            status_code=400,
            detail="No puedes usar last_days al mismo tiempo que start_date o end_date."
        )

    mongo_query = {}
    applied_filters = {
        "q": q,
        "severity": severity,
        "start_date": start_date,
        "end_date": end_date,
        "last_days": last_days,
    }

    if severity is not None:
        mongo_query["event.severity"] = severity

    if q:
        safe_q = re.escape(q)
        regex = {"$regex": safe_q, "$options": "i"}
        mongo_query["$or"] = [
            {"actor.user.name": regex},
            {"actor.user.display_name": regex},
            {"actor.name": regex},
            {"actor.display_name": regex},
            {"actor.ip": regex},
            {"event.action": regex},
            {"event.category": regex},
            {"event.original_message": regex},
            {"resource.type": regex},
            {"resource.resource_type": regex},
            {"resource.name": regex},
            {"resource.id": regex},
        ]

    timestamp_filter = {}

    if last_days is not None:
        start_dt = datetime.now(timezone.utc) - timedelta(days=last_days)
        timestamp_filter["$gte"] = to_iso_z(start_dt)
    else:
        if start_date:
            start_dt = parse_date_param(start_date, end_of_day=False)
            timestamp_filter["$gte"] = to_iso_z(start_dt)

        if end_date:
            end_dt = parse_date_param(end_date, end_of_day=True)
            timestamp_filter["$lte"] = to_iso_z(end_dt)

    if timestamp_filter:
        mongo_query["timestamp"] = timestamp_filter

    return mongo_query, applied_filters
