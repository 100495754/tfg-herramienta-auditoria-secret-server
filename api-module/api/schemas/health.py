from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel


class ResourceStatus(BaseModel):
    cpu_percent: float
    ram_percent: float
    disk_percent: float


class InternalServiceHealth(BaseModel):
    name: str
    host: Optional[str] = None
    port: Optional[int] = None
    url: Optional[str] = None
    status: Literal["ok", "down"]
    detail: str
    latency_ms: Optional[float] = None
    source: Optional[str] = None
    timestamp: Optional[str] = None
    metrics: Optional[ResourceStatus] = None
    last_sync: Optional[dict] = None


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded", "down"]
    services: dict[str, InternalServiceHealth]