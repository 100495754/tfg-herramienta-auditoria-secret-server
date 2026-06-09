from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel


WhitelistEntityType = Literal["IP", "USER", "SECRET_NAME"]


class WhitelistItemResponse(BaseModel):
    id: str
    entity_type: WhitelistEntityType
    entity_value: str
    reason: Optional[str] = None
    is_active: bool
    created_by: Optional[str] = None
    created_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None


class WhitelistListResponse(BaseModel):
    total: int
    items: list[WhitelistItemResponse]


class CreateWhitelistRequest(BaseModel):
    value: str
    type: WhitelistEntityType
    reason: Optional[str] = None


class DeleteWhitelistResponse(BaseModel):
    message: str