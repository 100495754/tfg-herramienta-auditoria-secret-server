from fastapi import HTTPException, status
from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId

from api.services.connect_mongo import ConexionMongo
from config import MONGO_COLLECTION_BLACKLIST


class BlacklistRepository:
    def __init__(self):
        # Abre la coleccion de exclusiones fuertes.
        self.db = ConexionMongo().database
        self.collection = self.db[MONGO_COLLECTION_BLACKLIST]

    def _serialize(self, doc: dict) -> dict:
        # Convierte ObjectId y campos internos a una respuesta sencilla.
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
        # Lista solo entradas vigentes, de mas nuevas a mas antiguas.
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
        # Evita duplicados activos antes de insertar una nueva exclusion.
        existing = self.collection.find_one(
            {
                "entity_type": entity_type,
                "entity_value": entity_value,
                "is_active": True,
            },
            {"_id": 1},
        )
        if existing:
            raise ValueError("La entrada ya existe en la blacklist")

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

    def soft_delete(self, blacklist_id: str) -> bool:
        # Desactiva la entrada para conservar trazabilidad historica.
        try:
            object_id = ObjectId(blacklist_id)
        except InvalidId:
            raise ValueError("ID de blacklist inválido")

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


class BlacklistService:
    def __init__(self, repository: BlacklistRepository):
        # Centraliza reglas de negocio sobre el repositorio.
        self.repository = repository

    def get_blacklist(self) -> dict:
        # Devuelve la lista con su contador para el frontend.
        items = self.repository.find_all_active()
        return {
            "total": len(items),
            "items": items,
        }

    def create_blacklist_entry(
        self,
        value: str,
        entry_type: str,
        reason: str | None,
        created_by: str | None,
    ) -> dict:
        # Crea la entrada y transforma duplicados en conflicto HTTP.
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

    def delete_blacklist_entry(self, blacklist_id: str) -> dict:
        # Valida el borrado logico y comunica si no habia nada que borrar.
        try:
            deleted = self.repository.soft_delete(blacklist_id)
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

        return {"message": "Entrada eliminada de la blacklist"}
