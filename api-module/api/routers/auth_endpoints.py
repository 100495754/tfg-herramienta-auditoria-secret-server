import base64
import io

import pyotp
import qrcode
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel

from api.utils.auth import (
    crear_token,
    verificar_token,
    get_usuario_actual,
    get_token_actual,
    eliminar_token,
)
from api.services.usuarios import UsuariosRepository
from config import API_PREFIX

router = APIRouter(tags=["Auth"])

usuarios_repo = UsuariosRepository()

ISSUER = "Secret Server Audit SIEM"


class RefreshRequest(BaseModel):
    refresh_token: str


class Verify2FARequest(BaseModel):
    temp_token: str
    code: str


class Enable2FARequest(BaseModel):
    secret: str
    code: str


class Disable2FARequest(BaseModel):
    code: str


@router.post("/login")
# Valida credenciales y entrega tokens, o un token temporal si el usuario usa 2FA.
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    usuario = usuarios_repo.buscar_usuario(form_data.username)

    if not usuario or not usuarios_repo.verificar_password(
        form_data.password,
        usuario["password_hash"]
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos",
        )

    if usuario.get("totp_enabled"):
        temp_token = crear_token({"sub": usuario["username"]}, tipo="2fa_pending")
        return {"requires_2fa": True, "temp_token": temp_token}

    access_token = crear_token({"sub": usuario["username"]}, tipo="access")
    refresh_token = crear_token({"sub": usuario["username"]}, tipo="refresh")

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }


@router.post("/logout")
# Invalida el token actual para cerrar la sesion en servidor.
def logout(token_actual: str = Depends(get_token_actual)):
    eliminar_token(token_actual)
    return {"message": "Logout correcto. Token invalidado."}


@router.post("/auth/refresh")
# Cambia un refresh token valido por un nuevo access token.
def refresh_token(request: RefreshRequest):
    payload = verificar_token(request.refresh_token)

    if payload is None or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token inválido o expirado",
        )

    nuevo_access_token = crear_token({"sub": payload["sub"]}, tipo="access")

    return {
        "access_token": nuevo_access_token,
        "token_type": "bearer",
    }


@router.get("/mi-perfil")
# Devuelve el usuario asociado al token autenticado.
def mi_perfil(usuario_actual: str = Depends(get_usuario_actual)):
    return {"usuario": usuario_actual}


# Segundo factor de autenticacion.

@router.post("/auth/2fa/verify")
# Comprueba el codigo 2FA y completa el login pendiente.
def verify_2fa(request: Verify2FARequest):
    payload = verificar_token(request.temp_token)

    if payload is None or payload.get("type") != "2fa_pending":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de verificación inválido o expirado",
        )

    username = payload["sub"]
    totp_info = usuarios_repo.get_totp_info(username)

    if not totp_info.get("totp_enabled") or not totp_info.get("totp_secret"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El usuario no tiene 2FA activado",
        )

    totp = pyotp.TOTP(totp_info["totp_secret"])
    if not totp.verify(request.code, valid_window=1):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Código 2FA incorrecto",
        )

    eliminar_token(request.temp_token)

    access_token = crear_token({"sub": username}, tipo="access")
    refresh_token = crear_token({"sub": username}, tipo="refresh")

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


@router.get("/auth/2fa/status")
# Indica si el usuario tiene activado el segundo factor.
def get_2fa_status(usuario_actual: str = Depends(get_usuario_actual)):
    totp_info = usuarios_repo.get_totp_info(usuario_actual)
    return {"totp_enabled": bool(totp_info.get("totp_enabled", False))}


@router.post("/auth/2fa/setup")
# Genera el secreto TOTP y el QR que escaneara el usuario.
def setup_2fa(usuario_actual: str = Depends(get_usuario_actual)):
    secret = pyotp.random_base32()
    uri = pyotp.TOTP(secret).provisioning_uri(usuario_actual, issuer_name=ISSUER)

    img = qrcode.make(uri)
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    qr_b64 = base64.b64encode(buffer.getvalue()).decode()

    return {"secret": secret, "qr_image_base64": f"data:image/png;base64,{qr_b64}"}


@router.post("/auth/2fa/enable")
# Activa 2FA despues de verificar el primer codigo.
def enable_2fa(request: Enable2FARequest, usuario_actual: str = Depends(get_usuario_actual)):
    totp = pyotp.TOTP(request.secret)
    if not totp.verify(request.code, valid_window=1):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Código incorrecto. Asegúrate de haber escaneado el QR.",
        )

    usuarios_repo.activar_totp(usuario_actual, request.secret)
    return {"message": "2FA activado correctamente"}


@router.post("/auth/2fa/disable")
# Desactiva 2FA tras confirmar un codigo valido.
def disable_2fa(request: Disable2FARequest, usuario_actual: str = Depends(get_usuario_actual)):
    totp_info = usuarios_repo.get_totp_info(usuario_actual)

    if not totp_info.get("totp_enabled") or not totp_info.get("totp_secret"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El usuario no tiene 2FA activado",
        )

    totp = pyotp.TOTP(totp_info["totp_secret"])
    if not totp.verify(request.code, valid_window=1):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Código 2FA incorrecto",
        )

    usuarios_repo.desactivar_totp(usuario_actual)
    return {"message": "2FA desactivado correctamente"}
