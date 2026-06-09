from fastapi import APIRouter, Depends

from api.utils.auth import get_usuario_actual
from api.schemas.blacklist import (
    BlacklistListResponse,
    BlacklistItemResponse,
    CreateBlacklistRequest,
    DeleteBlacklistResponse,
)
from api.services.blacklist_service import BlacklistService
from api.services.blacklist_service import BlacklistRepository
from config import API_PREFIX

router = APIRouter(prefix=API_PREFIX, tags=["Blacklist"])

blacklist_service = BlacklistService(BlacklistRepository())


@router.get("/config/blacklist", response_model=BlacklistListResponse)
# Devuelve las entradas activas de la blacklist.
def get_blacklist(usuario_actual: str = Depends(get_usuario_actual)):
    return blacklist_service.get_blacklist()


@router.post("/config/blacklist", response_model=BlacklistItemResponse, status_code=201)
# Crea una entrada para excluir usuarios, IPs o recursos del analisis normal.
def create_blacklist_entry(
    request: CreateBlacklistRequest,
    usuario_actual: str = Depends(get_usuario_actual),
):
    return blacklist_service.create_blacklist_entry(
        value=request.value,
        entry_type=request.type,
        reason=request.reason,
        created_by=usuario_actual,
    )


@router.delete("/config/blacklist/{blacklist_id}", response_model=DeleteBlacklistResponse)
# Marca una entrada como eliminada sin borrarla fisicamente de Mongo.
def delete_blacklist_entry(
    blacklist_id: str,
    usuario_actual: str = Depends(get_usuario_actual),
):
    return blacklist_service.delete_blacklist_entry(blacklist_id)
