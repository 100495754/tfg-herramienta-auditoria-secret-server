from fastapi import APIRouter, Depends

from api.utils.auth import get_usuario_actual
from api.services.policies_service import PoliciesRepository
from api.schemas.policies import PoliciesResponse, UpdatePoliciesRequest
from api.services.policies_service import PoliciesService
from config import API_PREFIX

router = APIRouter(prefix=API_PREFIX, tags=["Policies"])

policies_service = PoliciesService(PoliciesRepository())


@router.get("/config/policies", response_model=PoliciesResponse)
# Lee la politica activa de horario laboral y umbral de riesgo.
def get_policies(usuario_actual: str = Depends(get_usuario_actual)):
    return policies_service.get_policies()


@router.put("/config/policies", response_model=PoliciesResponse)
# Actualiza los parametros globales que usa el motor de analisis.
def update_policies(
    request: UpdatePoliciesRequest,
    usuario_actual: str = Depends(get_usuario_actual),
):
    return policies_service.update_policies(
        work_hours=request.work_hours.model_dump(),
        risk_threshold=request.risk_threshold,
    )
