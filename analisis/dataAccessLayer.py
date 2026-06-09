from pymongo import MongoClient
from datetime import datetime, timedelta, timezone
import asyncio
import json
import logging
import sys


from config import (
    MONGO_HOST,
    MONGO_PORT,
    MONGO_DB_NAME,
    MONGO_URI,
    MONGO_COLLECTION_EVENTS,
    MONGO_COLLECTION_ALERTS,
    MONGO_COLLECTION_EXCLUSIONS,
    MONGO_COLLECTION_WHITELIST,
    MONGO_COLLECTION_BLACKLIST,
    MONGO_COLLECTION_RULES,
    MONGO_COLLECTION_SETTINGS,
    MONGO_COLLECTION_TRAINING,
    ANALYSIS_TCP_HOST,
    ANALYSIS_TCP_PORT,
)

# Logger comun para las operaciones de MongoDB y el listener TCP
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

class DataAccessLayer:
    def __init__(self, mongo_uri: str | None = None, db_name: str | None = None):
        """Abre la conexion con MongoDB y prepara el callback de logs"""
        self.uri = mongo_uri or MONGO_URI or f"mongodb://{MONGO_HOST}:{MONGO_PORT}"
        self.db_name = db_name or MONGO_DB_NAME
        self.client = MongoClient(self.uri)
        self.database = self.client.get_database(self.db_name)
        self.on_log_received = None  # callback inyectado por AnalysisEngine

    def _generate_uri(self):
        """Construye una URI Mongo legacy a partir de ip y puerto"""
        return f"mongodb://{self.ip}:{self.puerto}"
    
    # Funciones de consulta usadas en pruebas manuales
    def get_unprocessed_logs(self, name):
        """Recupera un log de un actor concreto"""
        events = self.database.get_collection(MONGO_COLLECTION_EVENTS)
        query = { "actor.name": { "$regex": f"^{name}$", "$options": "i" } }
        first=events.find_one(query)
        print(first)
    
    def get_historical_data(self, days):
        """Recupera logs de los ultimos N dias"""
        events = self.database.get_collection(MONGO_COLLECTION_EVENTS)
        fecha = datetime.now(timezone.utc) - timedelta(days=days)
        query = { "features.rt": { "$gte": fecha } }
        cursor = events.find(query)
        logs = list(cursor)
        print(f"Buscando logs desde: {fecha}")
        print(f"¡Se encontraron {len(logs)} logs en los últimos {days} días!")
    
    def update_log(self, log):
        """Reemplaza un evento completo en MongoDB"""
        events = self.database.get_collection(MONGO_COLLECTION_EVENTS)
        log_id = log.get("_id")
        if log_id:
            filtro = {"_id": log_id}
        else:
            # Los logs del recolector no siempre traen _id; se usa una clave compuesta
            filtro = {
                "timestamp": log.get("timestamp"),
                "actor.name": log.get("actor", {}).get("name"),
                "event.code": log.get("event", {}).get("code"),
            }
        resultado = events.replace_one(filtro, log)
        return resultado.modified_count # Devuelve 1 si se ha modificado 0 si no
    
    def update_log_analysis(
        self,
        log: dict,
        risk_score: float,
        is_anomaly: bool,
        features: dict,
        preliminary_risk_score: float | None = None,
        contextual_risk_score: float | None = None,
        risk_factors: list | None = None,
        enrichment: dict | None = None,
    ):
        """Actualiza solo el bloque analysis y el enriquecimiento del evento"""
        events = self.database.get_collection(MONGO_COLLECTION_EVENTS)

        log_id = log.get("_id")

        if log_id:
            filtro = {"_id": log_id}
        else:
            ts = log.get("timestamp", "")
            try:
                from datetime import datetime as _dt
                ts_dt = _dt.fromisoformat(ts.replace("Z", "+00:00")) if isinstance(ts, str) else ts
            except Exception:
                ts_dt = ts

            filtro = {
                "timestamp": ts_dt,
                "actor.name": log.get("actor", {}).get("name"),
                "event.code": log.get("event", {}).get("code"),
            }

        analysis_doc = {
            "risk_score": float(risk_score),
            "is_anomaly": bool(is_anomaly),
            "features": features or {},
        }

        if preliminary_risk_score is not None:
            analysis_doc["preliminary_risk_score"] = float(preliminary_risk_score)

        if contextual_risk_score is not None:
            analysis_doc["contextual_risk_score"] = float(contextual_risk_score)

        if risk_factors is not None:
            analysis_doc["risk_factors"] = risk_factors

        set_doc = {
            "analysis": analysis_doc,
        }

        if enrichment is not None:
            set_doc["enrichment"] = enrichment

        events.update_one(filtro, {"$set": set_doc})
        return 0
    

    def _fetch_list_by_type(self, collection_name: str, tipo: str) -> list:
        """Recupera valores activos de una colección de whitelist/blacklist filtrados por tipo"""
        col = self.database.get_collection(collection_name)
        ahora = datetime.now(timezone.utc)
        query = {
            "is_active": True,
            "$or": [
                {"expires_at": None},                  # entrada permanente (valor null)
                {"expires_at": {"$exists": False}},    # campo ausente
                {"expires_at": {"$gt": ahora}},        # entrada con expiración futura
            ],
            "entity_type": tipo,
        }
        cursor = col.find(query, {"_id": 0, "entity_value": 1})
        return [doc["entity_value"] for doc in cursor]

    def fetch_whitelist(self, tipo: str) -> list:
        """Carga entradas activas de whitelist para un tipo concreto"""
        values = self._fetch_list_by_type(MONGO_COLLECTION_WHITELIST, tipo)
        logger.info("Whitelist '%s': %d entradas activas.", tipo, len(values))
        return values

    def fetch_blacklist(self, tipo: str) -> list:
        """Carga entradas activas de blacklist para un tipo concreto"""
        values = self._fetch_list_by_type(MONGO_COLLECTION_BLACKLIST, tipo)
        logger.info("Blacklist '%s': %d entradas activas.", tipo, len(values))
        return values

    def fetch_dynamic_rules(self) -> list:
        """Recupera reglas dinamicas activas desde MongoDB"""
        rules_col = self.database.get_collection(MONGO_COLLECTION_RULES)
        cursor = rules_col.find(
            {"is_active": True},
            {"_id": 0, "name": 1, "field_to_check": 1, "operator": 1,
             "target_value": 1, "risk_score": 1, "is_active": 1, "threshold": 1},
        )
        rules = list(cursor)
        logger.info("Reglas dinámicas activas cargadas: %d.", len(rules))
        return rules

    # Listener TCP del recolector
    async def _handle_rust_connection(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        """
        Esta función se ejecuta cada vez que Rust se conecta al puerto 9000
        Mantiene la conexión abierta leyendo línea por línea (Streaming)
        """
        addr = writer.get_extra_info('peername')
        logger.info(f"==== Conexión establecida con el Orquestador Rust desde {addr}====")

        try:
            # Cada linea recibida debe ser un JSON completo
            while True:
                data = await reader.readline()

                if not data: # Si data está vacío, significa que el recolector cerró la conexión 
                    logger.warning("Conexión cerrada por el lado de Rust (EOF).")
                    break 

                try:
                    log_str = data.decode('utf-8').strip() # bytes a texto UTF-8    
                    # Ignorar líneas vacías
                    if not log_str:
                        continue

                    audit_log = json.loads(log_str)

                    # Mongo/Rust pueden serializar fechas como BSON extended JSON
                    ts_raw = audit_log.get("timestamp")
                    if isinstance(ts_raw, dict):
                        date_val = ts_raw.get("$date", ts_raw)
                        ms = int(date_val.get("$numberLong", 0)) if isinstance(date_val, dict) else int(date_val)
                        from datetime import datetime as _dt, timezone as _tz
                        audit_log["timestamp"] = _dt.fromtimestamp(ms / 1000, tz=_tz.utc).isoformat().replace("+00:00", "Z")

                    actor_name = audit_log.get('actor', {}).get('name', 'Desconocido')
                    event_action = audit_log.get('event', {}).get('action', 'Acción Desconocida')
                    resource_name = audit_log.get('resource', {}).get('name', 'N/A')

                    logger.info(f"Recibido: Usuario '{actor_name}' realizó '{event_action}' sobre '{resource_name}'")
                    print(json.dumps(audit_log, indent=2))

                    if self.on_log_received:
                        await asyncio.get_event_loop().run_in_executor(
                            None, self.on_log_received, audit_log
                        )

                except json.JSONDecodeError as e:
                    logger.error(f"Error decodificando JSON de Rust: {e}. Datos crudos: {data}")
                except Exception as e:
                    logger.error(f"Error inesperado procesando el log: {e}")

        except asyncio.CancelledError:
            logger.info("El servidor se está apagando...")
        except Exception as e:
            logger.error(f"Error de red fatal: {e}")
        finally:
            logger.info("Cerrando el socket de conexión...")
            writer.close()
            await writer.wait_closed()


    async def start_listening(self, host: str | None = None, port: int | None = None):
        """
        Arranca el servidor TCP que recibe eventos desde el recolector
        """
        listen_host = host or ANALYSIS_TCP_HOST
        listen_port = port or ANALYSIS_TCP_PORT
        
        server = await asyncio.start_server(self._handle_rust_connection, listen_host, listen_port)
        
        addr = server.sockets[0].getsockname()
        logger.info(f"Módulo de Análisis Python escuchando en TCP {addr}")

        async with server:
            await server.serve_forever()

    # Helpers para /settings/model_status
    def get_model_status(self) -> dict | None:
        """Lee el estado actual del modelo en settings"""
        settings = self.database.get_collection(MONGO_COLLECTION_SETTINGS)
        return settings.find_one({"key": "model_status"}, {"_id": 0})

    def set_model_status(self, status_data: dict) -> None:
        """Guarda metricas y estado del ultimo entrenamiento"""
        settings = self.database.get_collection(MONGO_COLLECTION_SETTINGS)
        settings.update_one(
            {"key": "model_status"},
            {
                "$set": {
                    "key": "model_status",
                    **status_data,
                    "updated_at": datetime.now(timezone.utc),
                }
            },
            upsert=True,
        )

    def request_retrain(self) -> None:
        """Marca en Mongo una solicitud de reentrenamiento"""
        settings = self.database.get_collection(MONGO_COLLECTION_SETTINGS)
        settings.update_one(
            {"key": "model_status"},
            {
                "$set": {
                    "key": "model_status",
                    "status": "retraining_requested",
                    "last_execution_at": datetime.now(timezone.utc),
                    "message": "Reentrenamiento solicitado desde la API",
                    "updated_at": datetime.now(timezone.utc),
                }
            },
            upsert=True,
        )

    def mark_training_started(self) -> None:
        """Indica que el entrenamiento del modelo ha comenzado"""
        settings = self.database.get_collection(MONGO_COLLECTION_SETTINGS)
        settings.update_one(
            {"key": "model_status"},
            {
                "$set": {
                    "key": "model_status",
                    "status": "training",
                    "last_execution_at": datetime.now(timezone.utc),
                    "message": "Entrenamiento en curso",
                    "updated_at": datetime.now(timezone.utc),
                }
            },
            upsert=True,
        )

    def mark_training_failed(self, error_message: str) -> None:
        """Registra un fallo de entrenamiento y su mensaje"""
        settings = self.database.get_collection(MONGO_COLLECTION_SETTINGS)
        settings.update_one(
            {"key": "model_status"},
            {
                "$set": {
                    "key": "model_status",
                    "status": "failed",
                    "last_execution_at": datetime.now(timezone.utc),
                    "message": error_message,
                    "updated_at": datetime.now(timezone.utc),
                }
            },
            upsert=True,
        )

    def get_training_logs(self, days: int | None = None) -> list[dict]:
        """Carga logs de entrenamiento, completos o limitados por ventana temporal"""
        collection = self.database.get_collection(MONGO_COLLECTION_TRAINING)

        if days is None:
            cursor = collection.find({}).sort("timestamp", 1)
            logger.info("Cargando todos los logs de la colección '%s'", MONGO_COLLECTION_TRAINING)
        else:
            fecha = datetime.now(timezone.utc) - timedelta(days=days)
            fecha_iso = fecha.isoformat(timespec="milliseconds").replace("+00:00", "Z")
            cursor = collection.find({"timestamp": {"$gte": fecha_iso}}).sort("timestamp", 1)
            logger.info("Buscando logs desde: %s", fecha_iso)

        logs = list(cursor)
        logger.info("Se encontraron %d logs para entrenamiento", len(logs))
        return logs
    
    def create_alert(self, log: dict, risk_score: float, is_anomaly: bool) -> None:
        """Crea una alerta a partir del evento ya analizado"""
        alerts = self.database.get_collection(MONGO_COLLECTION_ALERTS)

        analysis = log.get("analysis", {}).copy()
        analysis["risk_score"] = float(risk_score)
        analysis["is_anomaly"] = bool(is_anomaly)

        doc = {
            "timestamp": log.get("timestamp"),
            "actor": log.get("actor", {}),
            "event": log.get("event", {}),
            "resource": log.get("resource", {}),
            "analysis": analysis,
            "enrichment": log.get("enrichment", {}),
            "status": "open",
            "feedback_comment": None,
            "resolved_at": None,
            "created_at": datetime.now(timezone.utc),
        }

        alerts.insert_one(doc)

    def save_system_event(self, source: str, level: str, event_type: str, message: str, details: dict):
        """Inserta un evento interno para que la API lo muestre"""
        doc = {
            "timestamp": datetime.now(timezone.utc),
            "source": source,
            "level": level,
            "event_type": event_type,
            "message": message,
            "details": details,
        }
        self.database["system_events"].insert_one(doc)



if __name__ == "__main__":
    try:
        trial = DataAccessLayer()
        tt=trial.fetch_whitelist("IP")
        print(tt)
        
    except KeyboardInterrupt:
        logger.info("Servidor detenido manualmente (Ctrl+C).")
