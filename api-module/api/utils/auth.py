from datetime import datetime, timedelta, timezone
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

from config import (
    JWT_SECRET_KEY,
    JWT_ALGORITHM,
    ACCESS_TOKEN_EXPIRE_MINUTES,
    REFRESH_TOKEN_EXPIRE_DAYS,
)

TOKENS_VALIDOS = set()

def registrar_token(token: str) -> None:
    # Mantiene una lista simple de tokens vivos en memoria.
    TOKENS_VALIDOS.add(token)

def eliminar_token(token: str) -> None:
    # Saca el token de la lista activa al cerrar sesion.
    TOKENS_VALIDOS.discard(token)

def token_esta_registrado(token: str) -> bool:
    # Comprueba que el token no haya sido invalidado manualmente.
    return token in TOKENS_VALIDOS

def crear_token(datos: dict, tipo: str = "access") -> str:
    """Crea un JWT. Dependiendo del tipo, le da una caducidad distinta."""
    payload = datos.copy()
    
    if tipo == "refresh":
        expira = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    elif tipo == "2fa_pending":
        expira = datetime.now(timezone.utc) + timedelta(minutes=5)
    else:
        expira = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        
    payload.update({"exp": expira, "type": tipo})
    token=jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)

    registrar_token(token)
    return token

def verificar_token(token: str) -> dict | None:
    # Decodifica el JWT solo si sigue registrado como valido.
    if not token_esta_registrado(token):
        return None
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload
    except JWTError:
        return None

def get_usuario_actual(token: str = Depends(oauth2_scheme)):
    # Dependencia FastAPI para proteger endpoints con access token.
    payload = verificar_token(token)
    
    if payload is None or payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de acceso inválido o expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return payload["sub"]

def get_token_actual(token: str = Depends(oauth2_scheme)) -> str:
    # Devuelve el token crudo cuando el endpoint necesita invalidarlo.
    payload = verificar_token(token)

    if payload is None or payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de acceso inválido o expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return token
