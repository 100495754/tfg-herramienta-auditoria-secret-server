from pydantic import BaseModel, Field


class MetricItem(BaseModel):
    value: float = Field(..., description="Valor actual de la métrica")
    trend_percentage: float = Field(..., description="Variación porcentual respecto al período anterior")
    trend_direction: str = Field(..., description="Dirección de la tendencia: 'up' o 'down'")


class DashboardMetrics(BaseModel):
    total_secret_accesses: MetricItem
    anomalies_detected: MetricItem
    out_of_hours_accesses: MetricItem
    average_risk_score: MetricItem


class DashboardStatsResponse(BaseModel):
    metrics: DashboardMetrics