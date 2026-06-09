from pydantic import BaseModel, Field


class UpdateRetentionRequest(BaseModel):
    retention_months: int = Field(..., ge=1, le=120)


class RetentionResponse(BaseModel):
    retention_months: int
    message: str


class PurgeResponse(BaseModel):
    deleted_count: int
    message: str