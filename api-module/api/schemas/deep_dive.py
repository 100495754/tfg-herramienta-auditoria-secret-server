from typing import Any, Optional
from pydantic import BaseModel


class DeepDiveFinding(BaseModel):
    type: str                    # identificador del hallazgo, ej: "stale_password"
    severity: str                # "high" | "medium" | "low"
    message: str
    details: dict[str, Any] = {}


class DeepDiveResponse(BaseModel):
    secret_id: int
    metadata: dict[str, Any]
    folder: Optional[dict[str, Any]] = None
    template: Optional[dict[str, Any]] = None
    permissions: list[dict[str, Any]] = []
    users: dict[str, Any] = {}          # user_id (str) → payload
    groups: dict[str, Any] = {}         # group_id (str) → payload
    group_roles: dict[str, Any] = {}    # group_id (str) → list of role payloads
    findings: list[DeepDiveFinding] = []
    risk_score: float = 0.0
