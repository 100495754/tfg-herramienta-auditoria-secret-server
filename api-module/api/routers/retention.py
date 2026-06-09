from fastapi import APIRouter, Depends

from api.utils.auth import get_usuario_actual
from api.services.retention_service import RetentionRepository
from api.schemas.retention import (
    UpdateRetentionRequest,
    RetentionResponse,
    PurgeResponse,
)
from api.services.retention_service import RetentionService
from config import API_PREFIX

router = APIRouter(prefix=API_PREFIX, tags=["Retention"])

retention_service = RetentionService(RetentionRepository())


@router.put("/config/retention", response_model=RetentionResponse)
# Cambia la ventana de retencion y recrea el indice TTL.
def update_retention(
    request: UpdateRetentionRequest,
    usuario_actual: str = Depends(get_usuario_actual),
):
    return retention_service.update_retention(
        retention_months=request.retention_months
    )


@router.delete("/config/retention/purge", response_model=PurgeResponse)
# Borra manualmente los logs que ya quedan fuera de la retencion.
def purge_retention(usuario_actual: str = Depends(get_usuario_actual)):
    return retention_service.purge_retention()
