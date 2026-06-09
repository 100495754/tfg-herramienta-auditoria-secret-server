from pydantic import BaseModel, Field


class WorkHours(BaseModel):
    start: str = Field(..., examples=["08:00"])
    end: str = Field(..., examples=["18:00"])
    days: list[str] = Field(default_factory=lambda: ["Mon", "Tue", "Wed", "Thu", "Fri"])


class PoliciesResponse(BaseModel):
    work_hours: WorkHours
    risk_threshold: float


class UpdatePoliciesRequest(BaseModel):
    work_hours: WorkHours
    risk_threshold: float = Field(..., ge=0.0, le=1.0)