from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException, status

from api.services.connect_mongo import ConexionMongo
from config import MONGO_COLLECTION_RULES


class RulesRepository:
    def __init__(self):
        # Conecta con la coleccion de reglas dinamicas.
        self.db = ConexionMongo().database
        self.collection = self.db[MONGO_COLLECTION_RULES]

    def _serialize(self, doc: dict) -> dict:
        # Expone una version limpia del documento almacenado.
        return {
            "id": str(doc["_id"]),
            "rule_id": doc.get("rule_id"),
            "name": doc.get("name"),
            "field_to_check": doc.get("field_to_check"),
            "operator": doc.get("operator"),
            "target_value": doc.get("target_value"),
            "risk_score": doc.get("risk_score"),
            "enabled": doc.get("is_active", True),
            "hit_count": doc.get("hit_count", 0),
            "threshold": doc.get("threshold"),
        }

    def find_all(self) -> list[dict]:
        # Ordena por nombre para que la configuracion sea facil de revisar.
        cursor = self.collection.find().sort("name", 1)
        return [self._serialize(doc) for doc in cursor]

    def create_rule(
        self,
        name: str,
        enabled: bool,
        risk_score: float,
        field_to_check: str,
        operator: str,
        target_value,
        threshold: float | None = None,
    ) -> dict:
        # Inserta una regla con contador inicial de aciertos.
        document = {
            "rule_id": f"rule_{str(ObjectId())}",
            "name": name,
            "field_to_check": field_to_check,
            "operator": operator,
            "target_value": target_value,
            "risk_score": risk_score,
            "is_active": enabled,
            "hit_count": 0,
        }

        if threshold is not None:
            document["threshold"] = threshold

        result = self.collection.insert_one(document)
        created = self.collection.find_one({"_id": result.inserted_id})

        return self._serialize(created)

    def update_rule(self, rule_id: str, enabled: bool | None, threshold: float | None) -> dict | None:
        # Actualiza solo los campos editables desde la interfaz.
        try:
            object_id = ObjectId(rule_id)
        except InvalidId:
            raise ValueError("ID de regla inválido")

        update_data = {}

        if enabled is not None:
            update_data["is_active"] = enabled

        if threshold is not None:
            update_data["threshold"] = threshold

        if not update_data:
            raise ValueError("No se ha enviado ningún campo para actualizar")

        result = self.collection.find_one_and_update(
            {"_id": object_id},
            {"$set": update_data},
            return_document=True,
        )

        if not result:
            return None

        return self._serialize(result)

    def hard_delete(self, rule_id: str) -> bool:
        # Borra la regla porque estas configuraciones no requieren historico.
        try:
            object_id = ObjectId(rule_id)
        except InvalidId:
            raise ValueError("ID de regla inválido")

        result = self.collection.delete_one({"_id": object_id})
        return result.deleted_count > 0


class RulesService:
    def __init__(self, repository: RulesRepository):
        # Mantiene la validacion HTTP fuera del repositorio.
        self.repository = repository

    def get_rules(self) -> dict:
        # Devuelve reglas y total para la tabla de configuracion.
        items = self.repository.find_all()
        return {
            "total": len(items),
            "items": items,
        }

    def create_rule(
        self,
        name: str,
        enabled: bool,
        risk_score: float,
        field_to_check: str,
        operator: str,
        target_value,
        threshold: float | None = None,
    ) -> dict:
        # Crea una regla y convierte errores de validacion en HTTP 400.
        try:
            created = self.repository.create_rule(
                name=name,
                enabled=enabled,
                risk_score=risk_score,
                field_to_check=field_to_check,
                operator=operator,
                target_value=target_value,
                threshold=threshold,
            )
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e),
            )

        return created

    def update_rule(self, rule_id: str, enabled: bool | None, threshold: float | None) -> dict:
        # Distingue entre ID invalido, regla inexistente y actualizacion correcta.
        try:
            updated = self.repository.update_rule(
                rule_id=rule_id,
                enabled=enabled,
                threshold=threshold,
            )
        except ValueError as e:
            detail = str(e)

            if detail == "ID de regla inválido":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=detail,
                )

            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=detail,
            )

        if updated is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Regla no encontrada",
            )

        return updated
    
    def delete_rule(self, rule_id: str) -> dict:
        # Elimina una regla existente o informa de que no se encontro.
        try:
            deleted = self.repository.hard_delete(rule_id)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e),
            )

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Regla no encontrada",
            )

        return {"message": "Regla eliminada correctamente"}
