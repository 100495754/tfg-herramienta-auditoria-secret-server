from fastapi import APIRouter, Depends

from api.schemas.models import ModelRetrainResponse, ModelStatusResponse
from api.services.models_service import ModelsService
from api.services.models_service import ModelsRepository
from api.utils.auth import get_usuario_actual
from config import API_PREFIX

router = APIRouter(prefix=API_PREFIX, tags=["Models"])

models_service = ModelsService(ModelsRepository())


@router.post("/models/retrain", response_model=ModelRetrainResponse)
# Solicita un reentrenamiento del modelo y deja la peticion registrada.
def retrain_model(usuario_actual: str = Depends(get_usuario_actual)):
    return models_service.request_retrain()


@router.get("/models/status", response_model=ModelStatusResponse)
# Consulta el ultimo estado conocido del modelo de analisis.
def get_model_status(usuario_actual: str = Depends(get_usuario_actual)):
    return models_service.get_model_status()
