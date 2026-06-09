from fastapi import HTTPException, status

import math
from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId

from api.services.connect_mongo import ConexionMongo
from config import MONGO_COLLECTION_ALERTS


class AlertsRepository:
    def __init__(self):
        # Conecta con la coleccion donde el analizador deja las alertas.
        self.db = ConexionMongo().database
        self.collection = self.db[MONGO_COLLECTION_ALERTS]

    def _serialize(self, doc: dict) -> dict:
        # Adapta el documento de Mongo al contrato que espera el frontend.
        return {
            "id": str(doc["_id"]),
            "timestamp": doc.get("timestamp"),
            "actor": doc.get("actor") or {},
            "event": doc.get("event") or {},
            "resource": doc.get("resource") or {},
            "analysis": doc.get("analysis") or {},
            "status": doc.get("status", "open"),
            "feedback_comment": doc.get("feedback_comment"),
            "resolved_at": doc.get("resolved_at"),
        }

    def find_alerts(self, status: str = "open") -> list[dict]:
        # Busca alertas por estado, mostrando primero las mas recientes.
        cursor = (
            self.collection
            .find({"status": status})
            .sort("timestamp", -1)
        )
        return [self._serialize(doc) for doc in cursor]

    def find_alert_history(self, page: int, limit: int) -> tuple[list[dict], int, int]:
        # Recupera alertas ya tratadas con paginacion.
        query = {"status": {"$in": ["closed", "false_positive"]}}
        total = self.collection.count_documents(query)
        total_pages = math.ceil(total / limit) if total > 0 else 0
        skip = (page - 1) * limit

        cursor = (
            self.collection
            .find(query)
            .sort("resolved_at", -1)
            .skip(skip)
            .limit(limit)
        )

        return [self._serialize(doc) for doc in cursor], total, total_pages

    def update_alert(self, alert_id: str, status: str, feedback_comment: str | None) -> dict | None:
        # Cambia el estado de una alerta y marca cuando fue revisada.
        try:
            object_id = ObjectId(alert_id)
        except InvalidId:
            raise ValueError("ID de alerta inválido")

        update_data = {
            "status": status,
            "resolved_at": datetime.now(timezone.utc),
        }

        if feedback_comment is not None:
            update_data["feedback_comment"] = feedback_comment

        result = self.collection.find_one_and_update(
            {"_id": object_id},
            {"$set": update_data},
            return_document=True,
        )

        if not result:
            return None

        return self._serialize(result)
    



class AlertsService:
    def __init__(self, repository: AlertsRepository):
        # Se inyecta el repositorio para mantener separada la logica HTTP.
        self.repository = repository

    def get_alerts(self, status_filter: str = "open") -> dict:
        # Normaliza el filtro de estado antes de consultar Mongo.
        if status_filter not in {"open", "closed"}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El parámetro status debe ser 'open' o 'closed'.",
            )

        if status_filter == "closed":
            items, total, total_pages = self.repository.find_alert_history(page=1, limit=1000)
            return {
                "total": total,
                "items": items,
            }

        items = self.repository.find_alerts(status="open")
        return {
            "total": len(items),
            "items": items,
        }

    def get_alert_history(self, page: int, limit: int) -> dict:
        # Formatea la pagina de historico con metadatos de paginacion.
        items, total, total_pages = self.repository.find_alert_history(page=page, limit=limit)
        return {
            "page": page,
            "limit": limit,
            "total": total,
            "total_pages": total_pages,
            "items": items,
        }

    def update_alert(self, alert_id: str, status_value: str, feedback_comment: str | None) -> dict:
        # Traduce errores de dominio a respuestas HTTP claras.
        updated = self.repository.update_alert(
            alert_id=alert_id,
            status=status_value,
            feedback_comment=feedback_comment,
        )

        if updated is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Alerta no encontrada",
            )

        return updated
