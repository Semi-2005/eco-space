"""Sınıflar: panel görünümü, elle ışık, yönetici panelinden sınıf ekleme/düzenleme (K3-05)."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.auth import require_admin
from app.db import get_db, utcnow
from app.engine.precool import ac_direction
from app.models import Device, Room
from app.schemas import LightState, RoomIn, RoomInfo, RoomOut, RoomUpdate
from app.services.state import device_states, load_settings, outside_temperature, room_occupancy
from app.services.venue_names import default_room_name
from app.services.wording import venue_of

router = APIRouter(prefix="/api/rooms", tags=["rooms"])


@router.get("", response_model=list[RoomOut])
def list_rooms(request: Request, db: Session = Depends(get_db)) -> list[RoomOut]:
    """Sınıflar, anlık kişi sayısı ve cihazların bildirdiği son durum (docs/contracts.md, 4)."""
    settings = load_settings(db)
    now = utcnow()
    weather = getattr(request.app.state, "weather", None)
    outside_c, _ = outside_temperature(settings, weather.temperature_at if weather else None, now)
    rooms = db.scalars(select(Room).options(selectinload(Room.devices)).order_by(Room.id))
    result = []
    for room in rooms:
        occupancy = room_occupancy(db, room.id, settings, now)
        devices = device_states(room)
        ac = devices["ac"]
        mode = ac_direction(outside_c, ac.get("target_c"), settings) if ac and ac.get("on") else "yok"
        result.append(
            RoomOut(
                id=room.id,
                name=room.name,
                capacity=room.capacity,
                has_iot=room.has_iot,
                count=occupancy.count,
                count_ts=occupancy.count_ts,
                light=devices["light"],
                ac=ac,
                ac_mode=None if mode == "yok" else mode,
            )
        )
    return result


@router.post("/{room_id}/light", status_code=202)
def switch_light(room_id: str, command: LightState, request: Request, db: Session = Depends(get_db)) -> None:
    """Sınıfın ışığını elle açar ya da kapatır (duvardaki düğmenin paneldeki karşılığı).

    202: komut cihaza gönderildi. Yeni durum, cihaz bildirince `GET /api/rooms` içinde görünür.
    """
    room = db.get(Room, room_id)
    if room is None:
        raise HTTPException(404, "Sınıf bulunamadı")
    if not room.has_iot or all(device.kind != "light" for device in room.devices):
        raise HTTPException(409, "Bu sınıfta uzaktan yönetilen ışık yok")
    bridge = request.app.state.mqtt
    if bridge is None or not bridge.publish_command(room_id, "light", command.model_dump()):
        raise HTTPException(503, "Cihazlara ulaşılamıyor (MQTT bağlı değil)")


@router.post("", response_model=RoomInfo, status_code=201, dependencies=[Depends(require_admin)])
def create_room(body: RoomIn, db: Session = Depends(get_db)) -> Room:
    """Sınıf ekler; ışık ve klima kayıtları birlikte oluşur. Aynı kod varsa `409`.

    IoT'li yeni sınıfın simüle cihazları için simülatör `--rooms` ile o sınıfı da içerecek şekilde başlatılmalı.
    """
    if db.get(Room, body.id) is not None:
        raise HTTPException(409, f"Bu kodla bir sınıf zaten var: {body.id}")
    name = body.name or default_room_name(body.id, venue_of(load_settings(db)))
    room = Room(id=body.id, name=name, capacity=body.capacity, has_iot=body.has_iot)
    room.devices = [Device(kind="light", power_w=body.light_w), Device(kind="ac", power_w=body.ac_w)]
    db.add(room)
    db.commit()
    return room


@router.patch("/{room_id}", response_model=RoomInfo, dependencies=[Depends(require_admin)])
def update_room(room_id: str, changes: RoomUpdate, db: Session = Depends(get_db)) -> Room:
    """Yalnızca gönderilen alanları değiştirir (ad, kapasite, IoT var mı)."""
    room = db.get(Room, room_id)
    if room is None:
        raise HTTPException(404, "Sınıf bulunamadı")
    data = changes.model_dump(exclude_unset=True)
    if None in data.values():
        raise HTTPException(422, "Alanlar null olamaz; değiştirmek istemediğiniz alanı göndermeyin")
    for field, value in data.items():
        setattr(room, field, value)
    db.commit()
    return room


@router.delete("/{room_id}", status_code=204, dependencies=[Depends(require_admin)])
def delete_room(room_id: str, db: Session = Depends(get_db)) -> Response:
    """Sınıfı siler; cihazları, sayımları, dersleri ve görevleri de gider."""
    room = db.get(Room, room_id)
    if room is None:
        raise HTTPException(404, "Sınıf bulunamadı")
    db.delete(room)
    db.commit()
    return Response(status_code=204)
