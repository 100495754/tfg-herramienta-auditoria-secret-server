from fastapi import HTTPException, status

from datetime import datetime, timezone

from api.services.connect_mongo import ConexionMongo
from config import MONGO_COLLECTION_SETTINGS


class ModelsRepository:
    MODEL_STATUS_KEY = "model_status"

    def __init__(self):
        # El estado del modelo vive en settings como documento unico.
        self.db = ConexionMongo().database
        self.collection = self.db[MONGO_COLLECTION_SETTINGS]

    def get_model_status(self) -> dict | None:
        # Recupera la ultima ejecucion conocida del modelo.
        document = self.collection.find_one(
            {"key": self.MODEL_STATUS_KEY},
            {"_id": 0}
        )
        return document

    def upsert_model_status(self, status_data: dict) -> dict:
        # Actualiza metricas y metadatos de entrenamiento.
        document = {
            "key": self.MODEL_STATUS_KEY,
            **status_data,
            "updated_at": datetime.now(timezone.utc),
        }

        self.collection.update_one(
            {"key": self.MODEL_STATUS_KEY},
            {"$set": document},
            upsert=True,
        )

        return document

    def mark_retraining_requested(self) -> None:
        # Marca una solicitud para que analisis la recoja en su siguiente fase.
        self.collection.update_one(
            {"key": self.MODEL_STATUS_KEY},
            {
                "$set": {
                    "key": self.MODEL_STATUS_KEY,
                    "status": "retraining_requested",
                    "last_execution_at": datetime.now(timezone.utc),
                    "message": "Reentrenamiento solicitado desde la API",
                    "updated_at": datetime.now(timezone.utc),
                }
            },
            upsert=True,
        )

class ModelsService:
    def __init__(self, repository: ModelsRepository):
        # Encapsula el formato de respuesta para el frontend.
        self.repository = repository

    def get_model_status(self) -> dict:
        # Devuelve valores conocidos y deja None donde aun no hay metrica.
        document = self.repository.get_model_status()

        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No hay métricas del modelo registradas todavía",
            )

        return {
            "model_name": document.get("model_name", "IsolationForest"),
            "status": document.get("status", "unknown"),
            "precision": document.get("precision"),
            "recall": document.get("recall"),
            "f1_score": document.get("f1_score"),
            "contamination": document.get("contamination"),
            "n_estimators": document.get("n_estimators"),
            "trained_at": document.get("trained_at"),
            "last_execution_at": document.get("last_execution_at"),
            "training_rows": document.get("training_rows"),
            "message": document.get("message"),
        }

    def request_retrain(self) -> dict:
        # De momento se registra la intencion; analisis ejecutara el trabajo.
        self.repository.mark_retraining_requested()

        return {
            "message": "Solicitud de reentrenamiento registrada correctamente",
            "status": "retraining_requested",
        }
