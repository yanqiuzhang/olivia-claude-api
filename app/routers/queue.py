from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.db import get_db
from app.models.queue import Queue as QueueModel, QueueStatus
from app.schemas.queue import (
    QueueTakeRequest,
    QueueResponse,
    QueueTakeResponse,
)

router = APIRouter(prefix="/queue", tags=["queue"])


def generate_queue_number(db: Session) -> str:
    """Generate next queue number like A001, A002, etc."""
    today_count = db.query(func.count(QueueModel.id)).scalar() or 0
    return f"A{today_count + 1:03d}"


@router.post("/take", response_model=QueueTakeResponse)
async def take_number(request: QueueTakeRequest, db: Session = Depends(get_db)):
    """Take a queue number"""
    number = generate_queue_number(db)
    queue_entry = QueueModel(
        number=number,
        name=request.name,
        status=QueueStatus.waiting,
    )
    db.add(queue_entry)
    db.commit()
    db.refresh(queue_entry)
    return QueueTakeResponse(
        message=f"Successfully took number {number}",
        queue=queue_entry,
    )


@router.get("/list", response_model=list[QueueResponse])
async def get_waiting_list(db: Session = Depends(get_db)):
    """Get all waiting queue entries"""
    return (
        db.query(QueueModel)
        .filter(QueueModel.status == QueueStatus.waiting)
        .order_by(QueueModel.created_at)
        .all()
    )


@router.post("/call-next", response_model=QueueResponse)
async def call_next(db: Session = Depends(get_db)):
    """Call the next person in queue"""
    # Check if someone is already being served
    current_serving = (
        db.query(QueueModel)
        .filter(QueueModel.status == QueueStatus.serving)
        .first()
    )
    if current_serving:
        raise HTTPException(
            status_code=400,
            detail=f"Currently serving {current_serving.number}. Please complete current service first.",
        )

    # Get next waiting person
    next_in_queue = (
        db.query(QueueModel)
        .filter(QueueModel.status == QueueStatus.waiting)
        .order_by(QueueModel.created_at)
        .first()
    )
    if not next_in_queue:
        raise HTTPException(status_code=404, detail="No one waiting in queue")

    next_in_queue.status = QueueStatus.serving
    db.commit()
    db.refresh(next_in_queue)
    return next_in_queue


@router.patch("/{queue_id}/complete", response_model=QueueResponse)
async def complete_service(queue_id: int, db: Session = Depends(get_db)):
    """Mark current service as completed"""
    queue_entry = db.query(QueueModel).filter(QueueModel.id == queue_id).first()
    if not queue_entry:
        raise HTTPException(status_code=404, detail="Queue entry not found")

    if queue_entry.status != QueueStatus.serving:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot complete. Current status is '{queue_entry.status}'",
        )

    queue_entry.status = QueueStatus.completed
    db.commit()
    db.refresh(queue_entry)
    return queue_entry


@router.get("/current", response_model=QueueResponse | None)
async def get_current_serving(db: Session = Depends(get_db)):
    """Get the currently serving queue entry"""
    current = (
        db.query(QueueModel)
        .filter(QueueModel.status == QueueStatus.serving)
        .first()
    )
    if not current:
        raise HTTPException(status_code=404, detail="No one currently being served")
    return current
