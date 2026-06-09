from fastapi import APIRouter, Depends, Query

from api.schemas.system_events import SystemEventsListResponse
from api.services.system_events_service import SystemEventsService, SystemEventsRepository
from api.utils.auth import get_usuario_actual
from config import API_PREFIX

router = APIRouter(prefix=API_PREFIX, tags=["System Events"])

system_events_service = SystemEventsService(SystemEventsRepository())


@router.get("/system/events", response_model=SystemEventsListResponse)
# Devuelve los eventos internos recientes de recolector, analisis y worker.
def get_system_events(
    limit: int = Query(50, ge=1, le=500),
    usuario_actual: str = Depends(get_usuario_actual),
):
    return system_events_service.get_recent_events(limit=limit)
