from pathlib import Path
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def get_env(name: str, default: str | None = None) -> str:
    """Lee una variable de entorno o lanza error si es obligatoria"""
    value = os.getenv(name, default)
    if value is None:
        raise ValueError(f"Falta la variable de entorno obligatoria: {name}")
    return value


def get_env_int(name: str, default: int) -> int:
    """Lee una variable entera con valor por defecto"""
    value = os.getenv(name)
    if value is None or value == "":
        return default
    try:
        return int(value)
    except ValueError as e:
        raise ValueError(
            f"La variable {name} debe ser un entero. Valor recibido: {value}"
        ) from e


# =========================
# App / API
# =========================
APP_NAME = get_env("APP_NAME", "Audit API")
APP_ENV = get_env("APP_ENV", "development")
APP_HOST = get_env("APP_HOST", "0.0.0.0")
APP_PORT = get_env_int("APP_PORT", 8000)
API_PORT = get_env_int("API_PORT", APP_PORT)

LOG_LEVEL = get_env("LOG_LEVEL", "INFO")
API_PREFIX = get_env("API_PREFIX", "/api/v1")

CORS_ORIGINS = [
    origin.strip()
    for origin in get_env(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]


# =========================
# MongoDB
# =========================
MONGO_HOST = get_env("MONGO_HOST", "localhost")
MONGO_PORT = get_env_int("MONGO_PORT", 27017)
MONGO_DB_NAME = get_env("MONGO_DB_NAME", "tfg_auditoria")
MONGO_URI = get_env("MONGO_URI", "").strip()

MONGO_USER = get_env("MONGO_USER", "")
MONGO_PASSWORD = get_env("MONGO_PASSWORD", "")

MONGO_COLLECTION_EVENTS = get_env("MONGO_COLLECTION_EVENTS", "events")
MONGO_COLLECTION_DASHBOARD_STATS = get_env("MONGO_COLLECTION_DASHBOARD_STATS", "dashboard_stats")
MONGO_COLLECTION_ALERTS = get_env("MONGO_COLLECTION_ALERTS", "alerts")
MONGO_COLLECTION_USERS = get_env("MONGO_COLLECTION_USERS", "users")
MONGO_COLLECTION_SETTINGS = get_env("MONGO_COLLECTION_SETTINGS", "settings")
MONGO_COLLECTION_RULES = get_env("MONGO_COLLECTION_RULES", "dynamic_rules")
MONGO_COLLECTION_WHITELIST = get_env("MONGO_COLLECTION_WHITELIST", "whitelist")
MONGO_COLLECTION_BLACKLIST = get_env("MONGO_COLLECTION_BLACKLIST", "blacklist")
MONGO_COLLECTION_LOGS = get_env("MONGO_COLLECTION_LOGS", "events")
MONGO_COLLECTION_TRAINING = get_env("MONGO_COLLECTION_TRAINING", MONGO_COLLECTION_LOGS)
MONGO_COLLECTION_EXCLUSIONS = get_env("MONGO_COLLECTION_EXCLUSIONS", "exclusions")
MONGO_COLLECTION_RULES_STATS = get_env("MONGO_COLLECTION_RULES_STATS", "rules_stats")
MONGO_COLLECTION_FREQUENCY_ACCESS = get_env("MONGO_COLLECTION_FREQUENCY_ACCESS", "frequency_access")


# =========================
# JWT / Auth
# =========================
JWT_SECRET_KEY = get_env("JWT_SECRET_KEY", "cambiar_esto")
JWT_ALGORITHM = get_env("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = get_env_int("ACCESS_TOKEN_EXPIRE_MINUTES", 30)
REFRESH_TOKEN_EXPIRE_DAYS = get_env_int("REFRESH_TOKEN_EXPIRE_DAYS", 7)

ADMIN_EMAIL = get_env("ADMIN_EMAIL", "admin@local")
ADMIN_PASSWORD = get_env("ADMIN_PASSWORD", "admin123")


# =========================
# Listener TCP Python <-> Rust
# =========================
ANALYSIS_TCP_HOST = get_env("ANALYSIS_TCP_HOST", "0.0.0.0")
ANALYSIS_TCP_PORT = get_env_int("ANALYSIS_TCP_PORT", 9000)


# =========================
# Modelo ML y Dataset
# =========================
MODEL_PATH        = get_env("MODEL_PATH",        "/app/models/isolation_forest_model.pkl")
PREPROCESSOR_PATH = get_env("PREPROCESSOR_PATH", "/app/models/preprocessor_state.pkl")
DATASET_PATH      = get_env("DATASET_PATH",      "")


# =========================
# Health checks
# =========================
RUST_HEALTH_HOST = get_env("RUST_HEALTH_HOST", "127.0.0.1")
RUST_HEALTH_PORT = get_env_int("RUST_HEALTH_PORT", 8001)

PYTHON_HEALTH_HOST = get_env("PYTHON_HEALTH_HOST", "127.0.0.1")
PYTHON_HEALTH_PORT = get_env_int("PYTHON_HEALTH_PORT", 8000)


# =========================
# API Worker (deep-dive)
# =========================
WORKER_RPC_URL = get_env("WORKER_RPC_URL", "http://localhost:9200")
DEEP_DIVE_RISK_THRESHOLD = float(os.getenv("DEEP_DIVE_RISK_THRESHOLD", "0.4"))
ALERT_RISK_THRESHOLD  = float(os.getenv("ALERT_RISK_THRESHOLD", "0.7"))
CONTEXT_CACHE_TTL_MINUTES = int(os.getenv("CONTEXT_CACHE_TTL_MINUTES", "60"))
