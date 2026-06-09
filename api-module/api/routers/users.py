from fastapi import APIRouter, Depends, HTTPException, status

from api.utils.auth import get_usuario_actual
from api.schemas.users import CrearUsuarioRequest, UsuarioResponse, UsersListResponse
from api.services.usuarios import UsersService, UsuariosRepository
from config import API_PREFIX

router = APIRouter(prefix=API_PREFIX, tags=["Users"])

users_service = UsersService(UsuariosRepository())


@router.post("/usuarios", response_model=UsuarioResponse, status_code=status.HTTP_201_CREATED)
# Crea usuarios desde el endpoint historico usado por la API.
def crear_usuario_endpoint(
    request: CrearUsuarioRequest,
    usuario_actual: str = Depends(get_usuario_actual),
):
    try:
        return users_service.crear_usuario(
            username=request.username,
            password_plano=request.password,
            role=request.role,
            email=request.email,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        )

@router.get("/config/users", response_model=UsersListResponse)
# Lista los usuarios que pueden acceder al panel.
def listar_usuarios(usuario_actual: str = Depends(get_usuario_actual)):
    return users_service.listar_usuarios()


@router.post("/config/users", response_model=UsuarioResponse, status_code=status.HTTP_201_CREATED)
# Crea un usuario desde la pantalla de configuracion.
def crear_usuario(
    request: CrearUsuarioRequest,
    usuario_actual: str = Depends(get_usuario_actual),
):
    return users_service.crear_usuario(
        username=request.username,
        password=request.password,
        role=request.role,
        email=request.email,
    )
