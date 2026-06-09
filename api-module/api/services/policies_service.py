from fastapi import HTTPException, status

from datetime import datetime, timezone

from api.services.connect_mongo import ConexionMongo
from config import MONGO_COLLECTION_SETTINGS


class PoliciesRepository:
    def __init__(self):
        # Usa settings como almacen comun de configuracion global.
        self.db = ConexionMongo().database
        self.collection = self.db[MONGO_COLLECTION_SETTINGS]

    def get_policies(self) -> dict | None:
        # Busca la politica activa que consume el motor de analisis.
        return self.collection.find_one({"key": "global_policies"}, {"_id": 0})

    def upsert_policies(self, work_hours: dict, risk_threshold: float) -> dict:
        # Guarda la configuracion completa en un unico documento.
        document = {
            "key": "global_policies",
            "work_hours": work_hours,
            "risk_threshold": risk_threshold,
            "updated_at": datetime.now(timezone.utc),
        }

        self.collection.update_one(
            {"key": "global_policies"},
            {"$set": document},
            upsert=True,
        )

        return {
            "work_hours": work_hours,
            "risk_threshold": risk_threshold,
        }

class PoliciesService:
    def __init__(self, repository: PoliciesRepository):
        # Deja las decisiones HTTP fuera del acceso a datos.
        self.repository = repository

    def get_policies(self) -> dict:
        # Devuelve solo los campos que necesita la pantalla de politicas.
        document = self.repository.get_policies()

        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Configuración global no encontrada",
            )

        return {
            "work_hours": document["work_hours"],
            "risk_threshold": document["risk_threshold"],
        }

    def update_policies(self, work_hours: dict, risk_threshold: float) -> dict:
        # Persiste horario laboral y umbral de riesgo.
        return self.repository.upsert_policies(
            work_hours=work_hours,
            risk_threshold=risk_threshold,
        )
