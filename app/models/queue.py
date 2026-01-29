from sqlalchemy import Column, Integer, String, DateTime, Enum
from datetime import datetime, timezone
import enum

from app.db import Base


class QueueStatus(str, enum.Enum):
    waiting = "waiting"
    serving = "serving"
    completed = "completed"


class Queue(Base):
    __tablename__ = "queues"

    id = Column(Integer, primary_key=True, index=True)
    number = Column(String, nullable=False, unique=True, index=True)
    name = Column(String, nullable=False)
    status = Column(Enum(QueueStatus), default=QueueStatus.waiting, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
