from fastapi import APIRouter, Depends, HTTPException

from api.utils.auth import get_usuario_actual
from api.services.rules_service import RulesRepository
from api.schemas.rules import (
    DashboardSummaryResponse,
    DeleteRuleResponse,
    RuleItemResponse,
    RulesListResponse,
    UpdateRuleRequest,
    CreateRuleRequest,
)
from api.services.rules_service import RulesService
from config import API_PREFIX, MONGO_COLLECTION_STATS_RULES
from api.services.connect_mongo import ConexionMongo

router = APIRouter(prefix=API_PREFIX, tags=["Rules"])

rules_service = RulesService(RulesRepository())

dal = ConexionMongo()
STATS_COLLECTION = MONGO_COLLECTION_STATS_RULES


@router.get("/stats/rules/summary", response_model=DashboardSummaryResponse)
# Devuelve el resumen agregado de reglas para el panel de configuracion.
def get_main_stats(usuario_actual: str = Depends(get_usuario_actual)):
    db = dal.database
    document = db[STATS_COLLECTION].find_one(
        {"widget_id": "summary_metrics"},
        {"_id": 0}
    )

    if not document:
        raise HTTPException(status_code=404, detail="Widget de métricas resumen no encontrado")

    return DashboardSummaryResponse(**document)


@router.get("/config/rules", response_model=RulesListResponse)
# Lista las reglas dinamicas configuradas por el usuario.
def get_rules(usuario_actual: str = Depends(get_usuario_actual)):
    return rules_service.get_rules()


@router.post("/config/rules", response_model=RuleItemResponse)
# Crea una regla nueva para ajustar el scoring de riesgo.
def create_rule(
    request: CreateRuleRequest,
    usuario_actual: str = Depends(get_usuario_actual),
):
    return rules_service.create_rule(
        name=request.name,
        enabled=request.enabled,
        risk_score=request.risk_score,
        field_to_check=request.field_to_check,
        operator=request.operator,
        target_value=request.target_value,
        threshold=request.threshold,
    )


@router.patch("/config/rules/{rule_id}", response_model=RuleItemResponse)
# Modifica los campos editables de una regla existente.
def update_rule(
    rule_id: str,
    request: UpdateRuleRequest,
    usuario_actual: str = Depends(get_usuario_actual),
):
    return rules_service.update_rule(
        rule_id=rule_id,
        enabled=request.enabled,
        threshold=request.threshold,
    )


@router.delete("/config/rules/{rule_id}", response_model=DeleteRuleResponse)
# Elimina definitivamente una regla dinamica.
def delete_rule(
    rule_id: str,
    usuario_actual: str = Depends(get_usuario_actual),
):
    return rules_service.delete_rule(rule_id)
