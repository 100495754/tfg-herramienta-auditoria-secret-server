from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


class SystemStatusSnapshot(BaseModel):
    cpu_percent: float = 0.0
    ram_percent: float = 0.0
    disk_percent: float = 0.0


class SystemEventItemResponse(BaseModel):
    id: str
    timestamp: datetime
    source: str
    component: str
    event_type: str
    severity: Literal["info", "warning", "critical", "error"]
    code: str
    message: str
    status: SystemStatusSnapshot = Field(default_factory=SystemStatusSnapshot)
    thresholds: dict[str, float] = Field(default_factory=dict)
    dedupe_key: Optional[str] = None
    dedupe_window_start: Optional[datetime] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class SystemEventsListResponse(BaseModel):
    limit: int
    total: int
    items: list[SystemEventItemResponse]