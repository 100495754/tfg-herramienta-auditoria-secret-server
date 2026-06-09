from fastapi import APIRouter, Depends, Query

from api.utils.auth import get_usuario_actual
from api.schemas.alerts import (
    AlertsHistoryResponse,
    AlertsListResponse,
    AlertItemResponse,
    UpdateAlertRequest,
)
from api.services.alerts_service import AlertsService
from api.services.alerts_service import AlertsRepository
from config import API_PREFIX

router = APIRouter(prefix=API_PREFIX, tags=["Alerts"])

alerts_service = AlertsService(AlertsRepository())


@router.get("/alerts", response_model=AlertsListResponse)
# Lista las alertas segun su estado actual.
def get_alerts(
    status: str = Query("open"),
    usuario_actual: str = Depends(get_usuario_actual),
):
    return alerts_service.get_alerts(status_filter=status)


@router.patch("/alerts/{alert_id}", response_model=AlertItemResponse)
# Actualiza el estado de una alerta y guarda el comentario del analista.
def update_alert(
    alert_id: str,
    request: UpdateAlertRequest,
    usuario_actual: str = Depends(get_usuario_actual),
):
    return alerts_service.update_alert(
        alert_id=alert_id,
        status_value=request.status,
        feedback_comment=request.feedback_comment,
    )


@router.get("/alerts/history", response_model=AlertsHistoryResponse)
# Devuelve el historico paginado de alertas revisadas.
def get_alert_history(
    page: int = Query(1, ge=1),
    limit: int = Query(25, ge=1, le=200),
    usuario_actual: str = Depends(get_usuario_actual),
):
    return alerts_service.get_alert_history(page=page, limit=limit)
