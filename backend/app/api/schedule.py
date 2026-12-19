"""Ders programı API'si (K2-08): dersler, sınavlar ve iptaller.

Beklenen kişi sayısı yalnızca buradan gelir; ön soğutma (K2-12) ve boş sınıf
bulucu (K3-07) bu kayıtları kullanır.
"""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import AwareDatetime
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.auth import require_admin
from app.db import get_db
from app.models import Room, Schedule
from app.schemas import ScheduleIn, ScheduleOut, ScheduleUpdate

router = APIRouter(prefix="/api/schedule", tags=["schedule"])


def _require_room(db: Session, room_id: str) -> None:
    if db.get(Room, room_id) is None:
        raise HTTPException(404, f"Sınıf kayıtlı değil: {room_id}")


def _get(db: Session, schedule_id: int) -> Schedule:
    item = db.get(Schedule, schedule_id)
    if item is None:
        raise HTTPException(404, "Ders bulunamadı")
    return item


@router.get("", response_model=list[ScheduleOut])
def list_schedule(
    room_id: str | None = None,
    from_: AwareDatetime | None = Query(default=None, alias="from", description="Bu andan sonra biten dersler"),
    to: AwareDatetime | None = Query(default=None, description="Bu andan önce başlayan dersler"),
    db: Session = Depends(get_db),
) -> list[Schedule]:
    """Dersler başlangıç saatine göre sıralı. `from`/`to` verilirse bu aralıkla kesişenler."""
    query = select(Schedule)
    if room_id is not None:
        query = query.where(Schedule.room_id == room_id)
    if from_ is not None:
        query = query.where(Schedule.ends_at > from_)
    if to is not None:
        query = query.where(Schedule.starts_at < to)
    return list(db.scalars(query.order_by(Schedule.starts_at, Schedule.id)))


@router.post("", response_model=ScheduleOut, status_code=201, dependencies=[Depends(require_admin)])
def create_schedule(item: ScheduleIn, db: Session = Depends(get_db)) -> Schedule:
    _require_room(db, item.room_id)
    schedule = Schedule(**item.model_dump())
    db.add(schedule)
    db.commit()
    return schedule


@router.get("/{schedule_id}", response_model=ScheduleOut)
def get_schedule(schedule_id: int, db: Session = Depends(get_db)) -> Schedule:
    return _get(db, schedule_id)


@router.patch("/{schedule_id}", response_model=ScheduleOut, dependencies=[Depends(require_admin)])
def update_schedule(schedule_id: int, changes: ScheduleUpdate, db: Session = Depends(get_db)) -> Schedule:
    """Yalnızca gönderilen alanları değiştirir; dersi iptal etmek için `{"cancelled": true}`."""
    schedule = _get(db, schedule_id)
    data = changes.model_dump(exclude_unset=True)
    if None in data.values():
        raise HTTPException(422, "Alanlar null olamaz; değiştirmek istemediğiniz alanı göndermeyin")
    if "room_id" in data:
        _require_room(db, data["room_id"])
    starts_at: datetime = data.get("starts_at", schedule.starts_at)
    ends_at: datetime = data.get("ends_at", schedule.ends_at)
    if ends_at <= starts_at:
        raise HTTPException(422, "ends_at, starts_at'ten sonra olmalı")
    for field, value in data.items():
        setattr(schedule, field, value)
    db.commit()
    return schedule


@router.delete("/{schedule_id}", status_code=204, dependencies=[Depends(require_admin)])
def delete_schedule(schedule_id: int, db: Session = Depends(get_db)) -> Response:
    db.delete(_get(db, schedule_id))
    db.commit()
    return Response(status_code=204)
