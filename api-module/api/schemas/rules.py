from typing import Optional, Any

from pydantic import BaseModel, Field


class RuleItemResponse(BaseModel):
    id: str
    rule_id: Optional[str] = None
    name: str
    field_to_check: Optional[str] = None
    operator: Optional[str] = None
    target_value: Optional[str | int | float | bool | list[str]] = None
    risk_score: Optional[float] = None
    enabled: bool = True
    hit_count: int = 0
    threshold: Optional[float] = None


class RulesListResponse(BaseModel):
    total: int
    items: list[RuleItemResponse]


class CreateRuleRequest(BaseModel):
    name: str = Field(..., min_length=1)
    enabled: bool = True
    risk_score: float = Field(..., ge=0.0, le=1.0)
    field_to_check: str = Field(..., min_length=1)
    operator: str = Field(..., min_length=1)
    target_value: Any
    threshold: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class UpdateRuleRequest(BaseModel):
    enabled: Optional[bool] = None
    threshold: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class SummaryCardItem(BaseModel):
    label: str = Field(..., description="Título corto de la tarjeta")
    value: str = Field(..., description="Valor principal que se muestra en grande")
    subtitle: Optional[str] = Field(
        default=None,
        description="Texto secundario mostrado debajo del valor principal"
    )
    trend_percentage: Optional[float] = Field(
        default=None,
        description="Variación porcentual respecto al período anterior"
    )
    trend_direction: Optional[str] = Field(
        default=None,
        description="Dirección de la tendencia: 'up' o 'down'"
    )


class DashboardSummaryMetrics(BaseModel):
    alerts_triggered_7d: SummaryCardItem
    active_rules: SummaryCardItem
    critical_risk_detected: SummaryCardItem


class DashboardSummaryResponse(BaseModel):
    metrics: DashboardSummaryMetrics


class DeleteRuleResponse(BaseModel):
    message: str