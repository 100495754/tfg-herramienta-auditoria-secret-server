from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


AlertStatus = Literal["open", "closed", "false_positive"]


class AlertItemResponse(BaseModel):
    id: str
    timestamp: Optional[str] = None
    actor: dict[str, Any] = Field(default_factory=dict)
    event: dict[str, Any] = Field(default_factory=dict)
    resource: dict[str, Any] = Field(default_factory=dict)
    analysis: dict[str, Any] = Field(default_factory=dict)
    status: AlertStatus = "open"
    feedback_comment: Optional[str] = None
    resolved_at: Optional[datetime] = None


class AlertsListResponse(BaseModel):
    total: int
    items: list[AlertItemResponse]


class AlertsHistoryResponse(BaseModel):
    page: int
    limit: int
    total: int
    total_pages: int
    items: list[AlertItemResponse]


class UpdateAlertRequest(BaseModel):
    status: Literal["closed", "false_positive"]
    feedback_comment: Optional[str] = None