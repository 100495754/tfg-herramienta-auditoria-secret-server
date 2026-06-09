from fastapi import HTTPException, status

from datetime import datetime, timezone, timedelta

from api.services.connect_mongo import ConexionMongo
from config import (
    MONGO_COLLECTION_SETTINGS,
    MONGO_COLLECTION_LOGS,
)


class RetentionRepository:
    SETTINGS_KEY = "retention_policy"
    TTL_INDEX_NAME = "idx_ttl_retention"

    def __init__(self):
        # Settings guarda la politica; logs aplica el TTL y el purgado.
        self.db = ConexionMongo().database
        self.settings_collection = self.db[MONGO_COLLECTION_SETTINGS]
        self.logs_collection = self.db[MONGO_COLLECTION_LOGS]

    def upsert_retention_months(self, retention_months: int) -> None:
        # Registra la ventana de retencion seleccionada por el usuario.
        self.settings_collection.update_one(
            {"key": self.SETTINGS_KEY},
            {
                "$set": {
                    "key": self.SETTINGS_KEY,
                    "retention_months": retention_months,
                    "updated_at": datetime.now(timezone.utc),
                }
            },
            upsert=True,
        )

    def get_retention_months(self) -> int | None:
        # Lee la ventana vigente para purgados manuales.
        document = self.settings_collection.find_one(
            {"key": self.SETTINGS_KEY},
            {"_id": 0, "retention_months": 1},
        )
        if not document:
            return None
        return document.get("retention_months")

    def recreate_ttl_index(self, retention_months: int) -> None:
        # Mongo solo permite cambiar el TTL recreando el indice.
        expire_after_seconds = retention_months * 30 * 24 * 60 * 60

        indexes = self.logs_collection.index_information()
        if self.TTL_INDEX_NAME in indexes:
            self.logs_collection.drop_index(self.TTL_INDEX_NAME)

        self.logs_collection.create_index(
            [("timestamp", 1)],
            name=self.TTL_INDEX_NAME,
            expireAfterSeconds=expire_after_seconds,
        )

    def purge_old_logs(self, retention_months: int) -> int:
        # El purgado manual usa el mismo criterio temporal que el TTL.
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=retention_months * 30)

        cutoff_iso = cutoff_date.isoformat(timespec="milliseconds").replace("+00:00", "Z")

        result = self.logs_collection.delete_many({
            "timestamp": {"$lt": cutoff_iso}
        })

        return result.deleted_count

class RetentionService:
    def __init__(self, repository: RetentionRepository):
        # Coordina politica almacenada e indice TTL.
        self.repository = repository

    def update_retention(self, retention_months: int) -> dict:
        # Actualiza configuracion y deja Mongo preparado para expirar logs.
        self.repository.upsert_retention_months(retention_months)
        self.repository.recreate_ttl_index(retention_months)

        return {
            "retention_months": retention_months,
            "message": "Política de retención actualizada correctamente",
        }

    def purge_retention(self) -> dict:
        # Ejecuta un borrado inmediato con la politica ya configurada.
        retention_months = self.repository.get_retention_months()

        if retention_months is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No existe política de retención configurada",
            )

        deleted_count = self.repository.purge_old_logs(retention_months)

        return {
            "deleted_count": deleted_count,
            "message": "Purgado manual completado",
        }
