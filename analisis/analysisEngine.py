import logging
import json
import os
import socket
import time
from pymongo import DESCENDING
from datetime import datetime, timezone
import sys
import threading
from dataAccessLayer import DataAccessLayer
from dataPreprocessor import DataPreprocessor
from mlDetector import MLDetector
from ruleBasedDetector import RuleBasedDetector
from config import (
    MONGO_COLLECTION_TRAINING,
    PREPROCESSOR_PATH,
    DATASET_PATH,
    DEEP_DIVE_RISK_THRESHOLD,
    ALERT_RISK_THRESHOLD,
)

from contextResolver import ContextResolver
from contextualRiskEvaluator import ContextualRiskEvaluator
from systemStatus import get_system_status
from dataCalculator import DataCalculator

SYSTEM_EVENTS_COLLECTION = "system_events"

CPU_WARNING_THRESHOLD = 85.0
RAM_WARNING_THRESHOLD = 80.0
DISK_WARNING_THRESHOLD = 90.0

_active_warnings = {
    "high_cpu": False,
    "high_ram": False,
    "high_disk": False,
}

# Logging sencillo para seguir el flujo del worker en consola
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

_ENTITY_TYPES = ("IP", "USER", "SECRET_NAME")
_CONFIG_RELOAD_INTERVAL = int(os.getenv("CONFIG_RELOAD_INTERVAL", "60"))

class AnalysisEngine:
    def __init__(self):
        """Inicializa detectores, acceso a datos y servicios auxiliares"""
        self.dal = DataAccessLayer()
        self.preprocessor = DataPreprocessor()
        self.ml_detector = MLDetector()
        self.rule_detector = RuleBasedDetector()

        self.context_resolver = ContextResolver(self.dal.database)
        self.contextual_risk_evaluator = ContextualRiskEvaluator()
        self.data_calculator = DataCalculator(self.dal.database)

        self._reload_detection_config()
        self.dal.on_log_received = self._process_incoming_log

    def _reload_detection_config(self):
        """Carga (o recarga) reglas dinámicas, whitelist y blacklist desde MongoDB"""
        try:
            whitelist = {t: self.dal.fetch_whitelist(t) for t in _ENTITY_TYPES}
            self.rule_detector.load_whitelist(whitelist)

            blacklist = {t: self.dal.fetch_blacklist(t) for t in _ENTITY_TYPES}
            self.rule_detector.load_blacklist(blacklist)

            rules = self.dal.fetch_dynamic_rules()
            self.rule_detector.load_dynamic_rules(rules)

            logger.info(
                "Config de detección recargada: %d reglas | "
                "whitelist IP=%d USER=%d SECRET=%d | "
                "blacklist IP=%d USER=%d SECRET=%d",
                len(rules),
                len(whitelist["IP"]), len(whitelist["USER"]), len(whitelist["SECRET_NAME"]),
                len(blacklist["IP"]), len(blacklist["USER"]), len(blacklist["SECRET_NAME"]),
            )
        except Exception:
            logger.exception("Error recargando configuración de detección")

    def _detection_config_reload_loop(self, interval_seconds: int = _CONFIG_RELOAD_INTERVAL):
        """Hilo daemon que recarga periódicamente la configuración de detección"""
        logger.info("Hilo de recarga de configuración iniciado (intervalo: %ds).", interval_seconds)
        while True:
            time.sleep(interval_seconds)
            self._reload_detection_config()

    def _process_incoming_log(self, audit_log: dict):
        """
        Procesa un log recibido por TCP

        Flujo:
        1. Calcula riesgo preliminar con reglas y modelo ML
        2. Si el riesgo lo justifica, pide contexto PAM al api_worker
        3. Calcula riesgo final, persiste el analisis y crea alerta si aplica
        """
        try:
            # Riesgo base por reglas configurables
            rule_score = self.rule_detector.detect(audit_log)

            # Riesgo estadistico a partir del vector del evento
            vector = self.preprocessor.preprocess_log(audit_log, is_training=False)
            ml_score, ml_is_anomaly = self.ml_detector.predict(vector)

            # IsolationForest devuelve valores negativos para eventos mas raros
            ml_risk = max(0.0, min(1.0, 0.5 - ml_score))

            preliminary_risk = max(rule_score, ml_risk)

            logger.info(
                "Riesgo preliminar calculado | rule=%.3f | ml=%.3f | preliminary=%.3f | ml_anomaly=%s",
                rule_score,
                ml_risk,
                preliminary_risk,
                ml_is_anomaly,
            )

            context = None
            contextual_result = {
                "risk_score": 0.0,
                "factors": [],
            }

            # El deep-dive solo se pide cuando el riesgo preliminar lo justifica
            if preliminary_risk >= DEEP_DIVE_RISK_THRESHOLD:
                secret_id = self._extract_secret_id_for_deep_dive(audit_log)

                if secret_id is not None:
                    logger.info(
                        "Riesgo preliminar %.3f supera threshold %.3f. Resolviendo contexto PAM para secret_id=%s",
                        preliminary_risk,
                        DEEP_DIVE_RISK_THRESHOLD,
                        secret_id,
                    )

                    context = self.context_resolver.resolve(audit_log)
                    contextual_result = self.contextual_risk_evaluator.evaluate(audit_log, context)

                    audit_log.setdefault("enrichment", {})
                    audit_log["enrichment"]["pam_context"] = context

                    secret_payload = self._extract_payload(context.get("secret_metadata"))
                    if secret_payload:
                        audit_log["enrichment"]["secret_metadata"] = secret_payload

                    logger.info(
                        "Riesgo contextual calculado | contextual=%.3f | factors=%d | used_deep_dive=%s",
                        contextual_result["risk_score"],
                        len(contextual_result["factors"]),
                        context.get("cache_status", {}).get("used_deep_dive"),
                    )
                else:
                    logger.info(
                        "Riesgo preliminar %.3f supera threshold %.3f, pero el evento no contiene un secret_id válido. Se omite deep-dive.",
                        preliminary_risk,
                        DEEP_DIVE_RISK_THRESHOLD,
                    )

            # El riesgo contextual puede elevar el preliminar, nunca reducirlo
            final_risk = max(
                preliminary_risk,
                contextual_result["risk_score"],
            )

            final_is_anomaly = final_risk >= ALERT_RISK_THRESHOLD

            audit_log["analysis"] = {
                "preliminary_risk_score": float(preliminary_risk),
                "contextual_risk_score": float(contextual_result["risk_score"]),
                "risk_score": float(final_risk),
                "is_anomaly": bool(final_is_anomaly),
                "ml_is_anomaly": bool(ml_is_anomaly),
                "risk_factors": contextual_result["factors"],
                "features": {},
            }

            # Se actualiza el evento original para que la API lea el analisis final
            self.dal.update_log_analysis(
                audit_log,
                risk_score=final_risk,
                is_anomaly=final_is_anomaly,
                features={},
                preliminary_risk_score=preliminary_risk,
                contextual_risk_score=contextual_result["risk_score"],
                risk_factors=contextual_result["factors"],
                enrichment=audit_log.get("enrichment"),
            )

            # La alerta solo nace si el riesgo final supera el umbral operativo
            if final_is_anomaly:
                self.dal.create_alert(audit_log, final_risk, final_is_anomaly)
                logger.info(
                    "Alerta creada | preliminary=%.3f | contextual=%.3f | final=%.3f",
                    preliminary_risk,
                    contextual_result["risk_score"],
                    final_risk,
                )
            else:
                logger.info(
                    "Sin alerta | preliminary=%.3f | contextual=%.3f | final=%.3f | threshold=%.3f",
                    preliminary_risk,
                    contextual_result["risk_score"],
                    final_risk,
                    ALERT_RISK_THRESHOLD,
                )

        except Exception:
            logger.exception("Error procesando log entrante en el pipeline de análisis")


    def _extract_secret_id_for_deep_dive(self, audit_log: dict) -> int | None:
        """Obtiene el secret_id que se usara para pedir contexto"""
        return self.context_resolver._extract_secret_id(audit_log)

    def _extract_payload(self, doc: dict | None) -> dict:
        """Extrae el payload de un documento cacheado si existe"""
        if not doc:
            return {}
        return doc.get("payload", doc)
    

    def train_models(self, days: int | None = None, model_name: str = "isolation_forest"):
        """Entrena el modelo con logs de MongoDB.
        days=None → todos los logs de MONGO_COLLECTION_TRAINING (colección completa)
        days=N    → solo los últimos N días
        """
        logger.info("Iniciando entrenamiento del modelo...")
        self.dal.mark_training_started()

        try:
            raw_logs = self.dal.get_training_logs(days=days)

            if not raw_logs:
                raise ValueError("No se encontraron logs para entrenamiento")

            logger.info("Se han recuperado %d logs crudos desde MongoDB.", len(raw_logs))

            logger.info("Ejecutando fit del preprocesador...")
            self.preprocessor.fit(raw_logs)

            logger.info("Vectorizando logs...")
            vectores = [self.preprocessor.preprocess_log(log, is_training=False) for log in raw_logs]

            logger.info("Entrenando modelo '%s'...", model_name)
            modelo, metrics = self.ml_detector.train_model(vectores, raw_logs, model_name=model_name)

            self.preprocessor.save_state(PREPROCESSOR_PATH)
            self.dal.set_model_status(metrics)

            logger.info("Entrenamiento completado correctamente.")
            return modelo, metrics

        except Exception as e:
            error_message = f"Entrenamiento fallido: {str(e)}"
            logger.exception(error_message)
            self.dal.mark_training_failed(error_message)
            raise

    def process_retrain_requests_forever(self, poll_seconds: int = 10, days: int = 30):
        """Escucha peticiones de reentrenamiento registradas en Mongo"""
        logger.info("Motor de análisis escuchando solicitudes de reentrenamiento...")

        while True:
            try:
                status_doc = self.dal.get_model_status()

                if status_doc and status_doc.get("status") == "retraining_requested":
                    logger.info("Solicitud de reentrenamiento detectada.")
                    self.train_models(days=days)

            except Exception:
                logger.exception("Error procesando la solicitud de reentrenamiento")

            time.sleep(poll_seconds)


# -----------------------------
# Monitorizacion de estado
# -----------------------------
SYSTEM_LOG_DIR = "system_status_logs"
SYSTEM_STATUS_HOST = os.getenv("PY_SYSTEM_STATUS_HOST", "0.0.0.0")
SYSTEM_STATUS_PORT = int(os.getenv("PY_SYSTEM_STATUS_PORT", "9101"))


def ensure_log_dir() -> None:
    """Crea la carpeta local donde se guardan snapshots de estado"""
    os.makedirs(SYSTEM_LOG_DIR, exist_ok=True)


def get_daily_log_path() -> str:
    """Devuelve la ruta del fichero diario de monitorizacion"""
    ensure_log_dir()
    date_str = datetime.now().strftime("%Y-%m-%d")
    return os.path.join(SYSTEM_LOG_DIR, f"system_status_{date_str}.txt")


def append_system_status_to_file(status: dict) -> None:
    """Añade una lectura de CPU, RAM y disco al log diario"""
    timestamp = datetime.now().isoformat()
    line = (
        f"[{timestamp}] "
        f"CPU={status['cpu_percent']:.2f}% | "
        f"RAM={status['ram_percent']:.2f}% | "
        f"DISK={status['disk_percent']:.2f}%\n"
    )

    with open(get_daily_log_path(), "a", encoding="utf-8") as f:
        f.write(line)


def system_status_logger_loop(engine, interval_seconds: int = 60) -> None:
    """Registra periodicamente estado del sistema y alertas internas"""
    logger.info("Hilo de monitorización de sistema iniciado.")
    while True:
        try:
            status = get_system_status()
            append_system_status_to_file(status)

            logger.info(
                "Estado del sistema -> CPU: %.2f%% | RAM: %.2f%% | Disco: %.2f%%",
                status["cpu_percent"],
                status["ram_percent"],
                status["disk_percent"],
            )

            check_and_store_system_warnings(engine.dal, status)

        except Exception:
            logger.exception("Error obteniendo o guardando el estado del sistema")

        time.sleep(interval_seconds)

# -----------------------------
# Servidor TCP para API module
# -----------------------------
def handle_status_client(conn: socket.socket, addr) -> None:
    """Atiende una conexion TCP del api-module para responder GET_STATUS"""
    try:
        data = conn.recv(1024).decode("utf-8", errors="ignore").strip()

        # Protocolo simple usado por el modulo API
        # GET_STATUS -> devuelve JSON
        if data == "GET_STATUS":
            status = get_system_status()
            response = {
                "source": "python-analysis-engine",
                "timestamp": datetime.now().isoformat(),
                "status": status,
            }
            conn.sendall((json.dumps(response) + "\n").encode("utf-8"))
        else:
            conn.sendall(b'{"error":"unknown_command"}\n')

    except Exception:
        logger.exception("Error atendiendo cliente de estado")
    finally:
        conn.close()

def check_and_store_system_warnings(dal, status: dict):
    """Guarda eventos cuando CPU, RAM o disco superan los umbrales"""
    checks = [
        (
            "high_cpu",
            status["cpu_percent"] > CPU_WARNING_THRESHOLD,
            "CPU usage exceeded threshold",
            {
                "cpu_percent": status["cpu_percent"],
                "threshold": CPU_WARNING_THRESHOLD,
            },
        ),
        (
            "high_ram",
            status["ram_percent"] > RAM_WARNING_THRESHOLD,
            "RAM usage exceeded threshold",
            {
                "ram_percent": status["ram_percent"],
                "threshold": RAM_WARNING_THRESHOLD,
            },
        ),
        (
            "high_disk",
            status["disk_percent"] > DISK_WARNING_THRESHOLD,
            "Disk usage exceeded threshold",
            {
                "disk_percent": status["disk_percent"],
                "threshold": DISK_WARNING_THRESHOLD,
            },
        ),
    ]

    for event_type, triggered, message, details in checks:
        was_active = _active_warnings[event_type]

        # Se activa ahora
        if triggered and not was_active:
            dal.save_system_event(
                source="python-analysis-engine",
                level="warning",
                event_type=event_type,
                message=message,
                details=details,
            )
            _active_warnings[event_type] = True

        # Se recupera ahora
        elif not triggered and was_active:
            dal.save_system_event(
                source="python-analysis-engine",
                level="info",
                event_type=f"{event_type}_recovered",
                message=f"{event_type} recovered",
                details=details,
            )
            _active_warnings[event_type] = False

def system_status_server(host: str = SYSTEM_STATUS_HOST, port: int = SYSTEM_STATUS_PORT) -> None:
    """Levanta el servidor TCP de estado consumido por api-module"""
    logger.info("Servidor de estado Python escuchando en %s:%s", host, port)

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((host, port))
        server.listen()

        while True:
            conn, addr = server.accept()
            threading.Thread(
                target=handle_status_client,
                args=(conn, addr),
                daemon=True
            ).start()

def main():
    """Arranca el motor de analisis y sus hilos de servicio"""
    logger.info("Iniciando Motor de Análisis...")

    engine = AnalysisEngine()
    # Hilo 1: logger periodico a txt
    threading.Thread(
        target=system_status_logger_loop,
        args=(engine, 60),
        daemon=True
    ).start()

    # Hilo 2: servidor de estado
    threading.Thread(
        target=system_status_server,
        daemon=True
    ).start()

    # Hilo 3: recarga periodica de reglas / whitelist / blacklist
    threading.Thread(
        target=engine._detection_config_reload_loop,
        daemon=True
    ).start()

    # Hilo 4: actualizacion periodica de dashboard_stats
    threading.Thread(
        target=engine.data_calculator.run_forever,
        daemon=True
    ).start()

    # Hilo 5: servidor TCP para recibir logs del recolector Rust
    import asyncio
    threading.Thread(
        target=lambda: asyncio.run(engine.dal.start_listening()),
        daemon=True
    ).start()

    # Cargar preprocesador y modelo desde disco si existen
    if engine.preprocessor.load_state(PREPROCESSOR_PATH):
        logger.info("Estado del preprocesador cargado desde disco.")
    else:
        logger.info("No hay modelo previo. Entrenando con la colección '120k_sintetico'...")
        try:
            engine.train_models(days=None)
        except Exception:
            logger.exception("Entrenamiento inicial fallido. El ML funcionará sin modelo.")

    # Modo servicio: escucha peticiones de reentrenamiento
    engine.process_retrain_requests_forever(poll_seconds=10, days=None)


if __name__ == "__main__":
    main()
