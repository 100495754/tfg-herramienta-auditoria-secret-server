from datetime import datetime, timezone
from fastapi import HTTPException, status
import bcrypt
from config import MONGO_COLLECTION_USERS
from api.services.connect_mongo import ConexionMongo

def _hash(password: str) -> bytes:
    # Genera un hash bcrypt nuevo para cada password.
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt())

def _verificar(password: str, hashed: str | bytes) -> bool:
    # Compara una password en claro contra el hash guardado.
    if isinstance(hashed, str):
        hashed = hashed.encode()
    return bcrypt.checkpw(password.encode(), hashed)


class UsuariosRepository:
    def __init__(self):
        # Abre la coleccion de usuarios de la aplicacion.
        self.db = ConexionMongo().database
        self.collection = self.db[MONGO_COLLECTION_USERS]

    def buscar_usuario(self, username: str) -> dict | None:
        # Busca solo usuarios activos para login.
        return self.collection.find_one(
            {"username": username, "is_active": True},
            {"_id": 0}
        )
    
    def listar_usuarios(self) -> list[dict]:
        # Lista usuarios sin exponer hashes de password.
        cursor = self.collection.find(
            {"is_active": True},
            {"_id": 0, "password_hash": 0}
        ).sort("username", 1)
        return list(cursor)

    def crear_usuario(
        self,
        username: str,
        password_plano: str,
        role: str = "auditor",
        email: str | None = None,
    ) -> dict:
        # Inserta un usuario activo con password hasheada.
        existing = self.collection.find_one({"username": username}, {"_id": 1})
        if existing:
            raise ValueError("El usuario ya existe")

        document = {
            "username": username,
            "email": email,
            "password_hash": _hash(password_plano),
            "role": role,
            "is_active": True,
            "created_at": datetime.now(timezone.utc),
        }

        self.collection.insert_one(document)
        document.pop("_id", None)
        return document

    def verificar_password(self, password_plano: str, password_hash: str) -> bool:
        # Delega la comprobacion bcrypt en el helper local.
        return _verificar(password_plano, password_hash)

    def get_totp_info(self, username: str) -> dict:
        # Recupera solo los campos necesarios para validar 2FA.
        doc = self.collection.find_one(
            {"username": username},
            {"_id": 0, "totp_secret": 1, "totp_enabled": 1}
        )
        return doc or {}

    def activar_totp(self, username: str, secret: str) -> None:
        # Guarda el secreto TOTP y activa el segundo factor.
        self.collection.update_one(
            {"username": username},
            {"$set": {"totp_secret": secret, "totp_enabled": True}}
        )

    def desactivar_totp(self, username: str) -> None:
        # Limpia el secreto y deja 2FA desactivado.
        self.collection.update_one(
            {"username": username},
            {"$set": {"totp_secret": None, "totp_enabled": False}}
        )
    





class UsersService:
    def __init__(self, repository: UsuariosRepository):
        # Encapsula respuestas HTTP sobre el repositorio de usuarios.
        self.repository = repository

    def listar_usuarios(self) -> dict:
        # Devuelve usuarios y total para la tabla de administracion.
        items = self.repository.listar_usuarios()
        return {
            "total": len(items),
            "items": items,
        }

    def crear_usuario(
        self,
        username: str,
        password: str,
        role: str,
        email: str | None,
    ) -> dict:
        # Crea el usuario o devuelve conflicto si ya existe.
        try:
            return self.repository.crear_usuario(
                username=username,
                password_plano=password,
                role=role,
                email=email,
            )
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=str(e),
            )
