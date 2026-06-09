from fastapi import APIRouter, Depends

from api.utils.auth import get_usuario_actual
from api.schemas.deep_dive import DeepDiveResponse
from api.services.deep_dive_service import DeepDiveService
from config import API_PREFIX

router = APIRouter(prefix=API_PREFIX, tags=["Secrets"])

deep_dive_service = DeepDiveService()


@router.get("/secrets/{secret_id}/deep-dive", response_model=DeepDiveResponse)
# Construye una vista ampliada de riesgo y contexto para un secreto.
def get_secret_deep_dive(
    secret_id: int,
    usuario_actual: str = Depends(get_usuario_actual),
):
    return deep_dive_service.run_deep_dive(secret_id)
