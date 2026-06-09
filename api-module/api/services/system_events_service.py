from api.services.connect_mongo import ConexionMongo

_SOURCE_TO_COMPONENT = {
    "rust-recolector": "recolector",
    "python-analysis-engine": "analizador",
    "api_worker": "api-worker",
}


class SystemEventsRepository:
    def __init__(self):
        # Lee eventos generados por los servicios internos.
        self.db = ConexionMongo().database
        self.collection = self.db["system_events"]

    def _serialize(self, doc: dict) -> dict:
        # Homogeneiza eventos de recolector, analisis y api_worker.
        details = doc.get("details") or doc.get("context") or {}

        # Cada evento suele traer una sola metrica; las demas quedan a 0.
        status = {
            "cpu_percent": float(details.get("cpu_percent", 0.0)),
            "ram_percent": float(details.get("ram_percent", 0.0)),
            "disk_percent": float(details.get("disk_percent", 0.0)),
        }

        # Los umbrales llegan en details con la clave "threshold".
        thresholds = {}
        if "threshold" in details:
            thresholds["threshold"] = float(details["threshold"])

        source = doc.get("source", "unknown")

        return {
            "id": str(doc["_id"]),
            "timestamp": doc["timestamp"],
            "source": source,
            "component": _SOURCE_TO_COMPONENT.get(source, source),
            "event_type": doc.get("event_type", "unknown"),
            "severity": doc.get("level", "info"),
            "code": doc.get("event_type", "UNKNOWN").upper(),
            "message": doc.get("message", ""),
            "status": status,
            "thresholds": thresholds,
            "dedupe_key": doc.get("dedupe_key"),
            "dedupe_window_start": doc.get("dedupe_window_start"),
            "metadata": {},
        }

    def get_recent_events(self, limit: int) -> list[dict]:
        # Devuelve los ultimos eventos, primero los mas recientes.
        cursor = (
            self.collection
            .find({})
            .sort("timestamp", -1)
            .limit(limit)
        )
        return [self._serialize(doc) for doc in cursor]

    def count_events(self) -> int:
        # Cuenta eventos para mostrar contexto junto al listado limitado.
        return self.collection.count_documents({})


class SystemEventsService:
    def __init__(self, repository: SystemEventsRepository):
        # Mantiene el formato de respuesta separado de Mongo.
        self.repository = repository

    def get_recent_events(self, limit: int) -> dict:
        # Empaqueta eventos recientes con limite y total disponible.
        items = self.repository.get_recent_events(limit=limit)
        total = self.repository.count_events()

        return {
            "limit": limit,
            "total": total,
            "items": items,
        }
