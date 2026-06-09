from fastapi import APIRouter, Depends

from api.utils.auth import get_usuario_actual
from api.schemas.whitelist import (
    WhitelistListResponse,
    WhitelistItemResponse,
    CreateWhitelistRequest,
    DeleteWhitelistResponse,
)
from api.services.whitelist_service import WhitelistService
from api.services.whitelist_service import WhitelistRepository
from config import API_PREFIX

router = APIRouter(prefix=API_PREFIX, tags=["Whitelist"])

whitelist_service = WhitelistService(WhitelistRepository())


@router.get("/config/whitelist", response_model=WhitelistListResponse)
# Devuelve las entradas activas que reducen ruido en el analisis.
def get_whitelist(usuario_actual: str = Depends(get_usuario_actual)):
    return whitelist_service.get_whitelist()


@router.post("/config/whitelist", response_model=WhitelistItemResponse, status_code=201)
# Crea una excepcion justificada para usuarios, IPs o recursos conocidos.
def create_whitelist_entry(
    request: CreateWhitelistRequest,
    usuario_actual: str = Depends(get_usuario_actual),
):
    return whitelist_service.create_whitelist_entry(
        value=request.value,
        entry_type=request.type,
        reason=request.reason,
        created_by=usuario_actual,
    )


@router.delete("/config/whitelist/{whitelist_id}", response_model=DeleteWhitelistResponse)
# Desactiva una entrada sin perder su trazabilidad.
def delete_whitelist_entry(
    whitelist_id: str,
    usuario_actual: str = Depends(get_usuario_actual),
):
    return whitelist_service.delete_whitelist_entry(whitelist_id)
