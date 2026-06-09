from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel


BlacklistEntityType = Literal["IP", "USER", "SECRET_NAME"]


class BlacklistItemResponse(BaseModel):
    id: str
    entity_type: BlacklistEntityType
    entity_value: str
    reason: Optional[str] = None
    is_active: bool
    created_by: Optional[str] = None
    created_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None


class BlacklistListResponse(BaseModel):
    total: int
    items: list[BlacklistItemResponse]


class CreateBlacklistRequest(BaseModel):
    value: str
    type: BlacklistEntityType
    reason: Optional[str] = None


class DeleteBlacklistResponse(BaseModel):
    message: str