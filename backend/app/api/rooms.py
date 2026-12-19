"""rooms API uç noktaları."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db import get_db, utcnow
from app.models import Room
from app.schemas import RoomOut
from app.services.state import device_states, load_settings, room_occupancy

router = APIRouter(prefix="/api/rooms", tags=["rooms"])


@router.get("", response_model=list[RoomOut])
def list_rooms(db: Session = Depends(get_db)) -> list[RoomOut]:
    """Sınıflar, anlık kişi sayısı ve cihazların bildirdiği son durum (docs/contracts.md, 4)."""
    settings = load_settings(db)
    now = utcnow()
    rooms = db.scalars(select(Room).options(selectinload(Room.devices)).order_by(Room.id))
    result = []
    for room in rooms:
        occupancy = room_occupancy(db, room.id, settings, now)
        devices = device_states(room)
        result.append(
            RoomOut(
                id=room.id,
                name=room.name,
                capacity=room.capacity,
                has_iot=room.has_iot,
                count=occupancy.count,
                count_ts=occupancy.count_ts,
                light=devices["light"],
                ac=devices["ac"],
            )
        )
    return result
