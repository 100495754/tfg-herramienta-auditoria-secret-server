from datetime import datetime, timezone
from fastapi import HTTPException


def parse_date_param(value: str, end_of_day: bool = False) -> datetime:
    """
    Acepta:
    - YYYY-MM-DD
    - ISO 8601, por ejemplo 2026-02-05T11:35:04Z
    """
    # Devuelve siempre fechas en UTC para comparar con Mongo.
    try:
        if len(value) == 10:
            dt = datetime.strptime(value, "%Y-%m-%d")
            if end_of_day:
                dt = dt.replace(hour=23, minute=59, second=59, microsecond=999000)
            else:
                dt = dt.replace(hour=0, minute=0, second=0, microsecond=0)
            return dt.replace(tzinfo=timezone.utc)

        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        else:
            dt = dt.astimezone(timezone.utc)

        return dt

    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"Formato de fecha inválido: {value}. Usa YYYY-MM-DD o ISO 8601."
        )


def to_iso_z(dt: datetime) -> str:
    """
    Convierte datetime a string ISO UTC compatible con timestamps guardados como texto.
    """
    # Mantiene el sufijo Z que usan los logs serializados.
    dt_utc = dt.astimezone(timezone.utc)
    return dt_utc.isoformat(timespec="milliseconds").replace("+00:00", "Z")
