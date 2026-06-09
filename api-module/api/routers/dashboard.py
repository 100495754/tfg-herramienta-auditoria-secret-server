from fastapi import APIRouter, Depends, HTTPException

from api.utils.auth import get_usuario_actual
from api.schemas import DashboardStatsResponse
from api.services.connect_mongo import ConexionMongo
from config import API_PREFIX, MONGO_COLLECTION_DASHBOARD_STATS, MONGO_COLLECTION_FREQUENCY_ACCESS

router = APIRouter(prefix=API_PREFIX, tags=["Dashboard"])

dal = ConexionMongo()
DASHBOARD_STATS_COLLECTION = MONGO_COLLECTION_DASHBOARD_STATS
FREQUENCY_ACCESS_COLLECTION = MONGO_COLLECTION_FREQUENCY_ACCESS


@router.get("/stats", response_model=DashboardStatsResponse)
# Devuelve las metricas principales ya calculadas por el modulo de analisis.
def get_main_stats(usuario_actual: str = Depends(get_usuario_actual)):
    db = dal.database
    document = db[DASHBOARD_STATS_COLLECTION].find_one({"widget_id": "main_metrics"}, {"_id": 0})
    if not document:
        raise HTTPException(status_code=404, detail="Widget de métricas no encontrado")
    return DashboardStatsResponse(**document)


@router.get("/charts/risk-trend")
# Recupera la serie temporal de riesgo para la grafica del dashboard.
def get_risk_trend(usuario_actual: str = Depends(get_usuario_actual)):
    db = dal.database
    document = db[DASHBOARD_STATS_COLLECTION].find_one({"widget_id": "risk_score_trend"}, {"_id": 0})
    if not document:
        raise HTTPException(status_code=404, detail="Widget no encontrado")
    return document


@router.get("/charts/risk-category")
# Agrupa el riesgo por categoria para el grafico circular.
def get_risk_category(usuario_actual: str = Depends(get_usuario_actual)):
    db = dal.database
    document = db[DASHBOARD_STATS_COLLECTION].find_one({"widget_id": "risk_per_category"}, {"_id": 0})
    if not document:
        raise HTTPException(status_code=404, detail="Widget no encontrado")
    return document


@router.get("/tables/recent-activity")
# Muestra los eventos recientes con mayor riesgo.
def get_recent_activity(usuario_actual: str = Depends(get_usuario_actual)):
    db = dal.database
    document = db[DASHBOARD_STATS_COLLECTION].find_one({"widget_id": "recent_high_risk"}, {"_id": 0})
    if not document:
        raise HTTPException(status_code=404, detail="Widget no encontrado")
    return document


@router.get("/charts/frequency-access")
# Devuelve la frecuencia de accesos agregada para la vista de actividad.
def get_frequency_access(usuario_actual: str = Depends(get_usuario_actual)):
    db = dal.database
    document = db[FREQUENCY_ACCESS_COLLECTION].find_one({"widget_id": "access_frequency"}, {"_id": 0})
    if not document:
        raise HTTPException(status_code=404, detail="Widget de frecuencia de accesos no encontrado")
    return document
