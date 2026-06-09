from typing import Any, Optional, Union
from pydantic import BaseModel, Field


class RawLogResponse(BaseModel):
    data: dict[str, Any]


class LogActorUser(BaseModel):
    name: Optional[str] = None
    id: Optional[Union[str, int]] = None
    display_name: Optional[str] = None


class LogActor(BaseModel):
    user: Optional[LogActorUser] = None
    ip: Optional[str] = None


class LogEvent(BaseModel):
    code: Optional[int] = None
    action: Optional[str] = None
    severity: Optional[int] = None
    category: Optional[str] = None
    original_message: Optional[str] = None


class LogResource(BaseModel):
    type: Optional[str] = None
    name: Optional[str] = None
    id: Optional[Union[str, int]] = None


class LogAnalysis(BaseModel):
    risk_score: Optional[float] = None
    is_anomaly: Optional[bool] = None
    features: dict[str, Any] = Field(default_factory=dict)


class LogItemResponse(BaseModel):
    id: str
    timestamp: Optional[str] = None
    ingested_at: Optional[str] = None
    actor: Optional[LogActor] = None
    event: Optional[LogEvent] = None
    resource: Optional[LogResource] = None
    analysis: Optional[LogAnalysis] = None


class LogsSearchResponse(BaseModel):
    page: int
    limit: int
    total: int
    total_pages: int
    filters: dict[str, Any]
    items: list[LogItemResponse]