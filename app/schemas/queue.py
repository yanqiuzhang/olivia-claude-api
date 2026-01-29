from pydantic import BaseModel
from datetime import datetime
from enum import Enum


class QueueStatus(str, Enum):
    waiting = "waiting"
    serving = "serving"
    completed = "completed"


class QueueTakeRequest(BaseModel):
    name: str


class QueueResponse(BaseModel):
    id: int
    number: str
    name: str
    status: QueueStatus
    created_at: datetime

    class Config:
        from_attributes = True


class QueueTakeResponse(BaseModel):
    message: str
    queue: QueueResponse
