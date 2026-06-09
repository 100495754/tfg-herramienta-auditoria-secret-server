from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class ModelStatusResponse(BaseModel):
    model_name: str
    status: str
    precision: Optional[float] = None
    recall: Optional[float] = None
    f1_score: Optional[float] = None
    contamination: Optional[float] = None
    n_estimators: Optional[int] = None
    trained_at: Optional[datetime] = None
    last_execution_at: Optional[datetime] = None
    training_rows: Optional[int] = None
    message: Optional[str] = None


class ModelRetrainResponse(BaseModel):
    message: str
    status: str