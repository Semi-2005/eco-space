"""Görev API'si (K2-09): IoT'si olmayan sınıflar için görevliye verilen görevler."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Task
from app.schemas import TaskOut
from app.services.tasks import complete_task

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.get("", response_model=list[TaskOut])
def list_tasks(
    status: Literal["open", "done"] | None = None,
    room_id: str | None = None,
    db: Session = Depends(get_db),
) -> list[Task]:
    """Görevler, en yenisi önce. `status` ve `room_id` ile süzülebilir."""
    query = select(Task)
    if status is not None:
        query = query.where(Task.status == status)
    if room_id is not None:
        query = query.where(Task.room_id == room_id)
    return list(db.scalars(query.order_by(Task.created_at.desc(), Task.id.desc())))


@router.post("/{task_id}/done", response_model=TaskOut)
def mark_done(task_id: int, db: Session = Depends(get_db)) -> Task:
    """Görevi "yapıldı" yapar (Telegram'daki butonun paneldeki karşılığı). Tekrar çağrılırsa değişmez."""
    task = complete_task(db, task_id)
    if task is None:
        raise HTTPException(404, "Görev bulunamadı")
    return task
