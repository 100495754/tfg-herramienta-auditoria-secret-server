from fastapi import APIRouter, Depends

from api.schemas.health import HealthResponse
from api.services.health_service import HealthService
from api.utils.auth import get_usuario_actual
from config import API_PREFIX, RUST_HEALTH_HOST, RUST_HEALTH_PORT, PYTHON_HEALTH_HOST, PYTHON_HEALTH_PORT, WORKER_RPC_URL

router = APIRouter(prefix=API_PREFIX, tags=["Health"])

health_service = HealthService(
    rust_host=RUST_HEALTH_HOST,
    rust_port=RUST_HEALTH_PORT,
    python_host=PYTHON_HEALTH_HOST,
    python_port=PYTHON_HEALTH_PORT,
    worker_rpc_url=WORKER_RPC_URL,
)


@router.get("/health", response_model=HealthResponse)
# Comprueba el estado de API, Mongo y servicios internos.
def get_health(usuario_actual: str = Depends(get_usuario_actual)):
    return health_service.get_health()
