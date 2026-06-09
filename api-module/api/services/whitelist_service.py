from fastapi import HTTPException, status
from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId

from api.services.connect_mongo import ConexionMongo
from config import MONGO_COLLECTION_WHITELIST


class WhitelistRepository:
    def __init__(self):
        # Abre la coleccion de excepciones permitidas.
        self.db = ConexionMongo().database
        self.collection = self.db[MONGO_COLLECTION_WHITELIST]

    def _serialize(self, doc: dict) -> dict:
        # Convierte el documento de Mongo a un formato estable para la API.
        return {
            "id": str(doc["_id"]),
            "entity_type": doc.get("entity_type"),
            "entity_value": doc.get("entity_value"),
            "reason": doc.get("reason"),
            "is_active": doc.get("is_active", True),
            "created_by": doc.get("created_by"),
            "created_at": doc.get("created_at"),
            "expires_at": doc.get("expires_at"),
        }

    def find_all_active(self) -> list[dict]:
        # Lista unicamente las excepciones activas.
        cursor = (
            self.collection
            .find({"is_active": True})
            .sort("created_at", -1)
        )
        return [self._serialize(doc) for doc in cursor]

    def create(
        self,
        entity_type: str,
        entity_value: str,
        reason: str | None,
        created_by: str | None,
    ) -> dict:
        # No permite duplicar una excepcion que ya esta activa.
        existing = self.collection.find_one(
            {
                "entity_type": entity_type,
                "entity_value": entity_value,
                "is_active": True,
            },
            {"_id": 1},
        )
        if existing:
            raise ValueError("La entrada ya existe en la whitelist")

        document = {
            "entity_type": entity_type,
            "entity_value": entity_value,
            "reason": reason,
            "is_active": True,
            "created_by": created_by,
            "created_at": datetime.now(timezone.utc),
            "expires_at": None,
        }

        result = self.collection.insert_one(document)
        document["_id"] = result.inserted_id
        return self._serialize(document)

    def soft_delete(self, whitelist_id: str) -> bool:
        # Desactiva la excepcion sin perder su fecha ni autor.
        try:
            object_id = ObjectId(whitelist_id)
        except InvalidId:
            raise ValueError("ID de whitelist inválido")

        result = self.collection.update_one(
            {"_id": object_id, "is_active": True},
            {
                "$set": {
                    "is_active": False,
                    "expires_at": datetime.now(timezone.utc),
                }
            },
        )

        return result.modified_count > 0


class WhitelistService:
    def __init__(self, repository: WhitelistRepository):
        # Encapsula la respuesta de API sobre el acceso a Mongo.
        self.repository = repository

    def get_whitelist(self) -> dict:
        # Devuelve las excepciones junto con el total.
        items = self.repository.find_all_active()
        return {
            "total": len(items),
            "items": items,
        }

    def create_whitelist_entry(
        self,
        value: str,
        entry_type: str,
        reason: str | None,
        created_by: str | None,
    ) -> dict:
        # Crea una excepcion y reporta duplicados como conflicto.
        try:
            return self.repository.create(
                entity_type=entry_type,
                entity_value=value,
                reason=reason,
                created_by=created_by,
            )
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=str(e),
            )

    def delete_whitelist_entry(self, whitelist_id: str) -> dict:
        # Comprueba que la excepcion exista antes de confirmarla como eliminada.
        try:
            deleted = self.repository.soft_delete(whitelist_id)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e),
            )

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Entrada no encontrada o ya desactivada",
            )

        return {"message": "Entrada eliminada de la whitelist"}
