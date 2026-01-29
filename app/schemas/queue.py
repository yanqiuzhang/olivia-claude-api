from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from enum import Enum


class QueueStatus(str, Enum):
    WAITING = "waiting"
    SERVING = "serving"
    COMPLETED = "completed"


class QueueItem(BaseModel):
    number: int
    status: QueueStatus
    created_at: Optional[datetime] = None


class CurrentServing(BaseModel):
    number: Optional[int] = None
    counter: Optional[str] = None


class QueueState(BaseModel):
    queue: list[QueueItem] = []
    current: Optional[CurrentServing] = None
    waiting_count: int = 0


class WebSocketMessage(BaseModel):
    type: str  # "state" | "update" | "error"
    data: dict
