"""IoT'si olmayan sınıflar için görevliye verilen görevler (K2-09).

Görevleri karar döngüsü açar (`app.services.control`). Telegram botu (K1-07)
açık görevleri buradan okuyup görevliye gönderir ve "Yapıldı" butonuna
basılınca `complete_task` ile kapatır; panel aynı işi `POST /api/tasks/{id}/done`
ile yapar.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import utcnow
from app.models import Task


def open_tasks(db: Session) -> list[Task]:
    return list(db.scalars(select(Task).where(Task.status == "open").order_by(Task.created_at, Task.id)))


def complete_task(db: Session, task_id: int) -> Task | None:
    """Görevi "yapıldı" yapar; zaten yapıldıysa dokunmaz. Görev yoksa None."""
    task = db.get(Task, task_id)
    if task is None:
        return None
    if task.status != "done":
        task.status = "done"
        task.done_at = utcnow()
        db.commit()
    return task
