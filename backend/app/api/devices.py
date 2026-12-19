"""Cihazlar (K3-05): her sınıfın ışığı ve kliması, gücü ve bildirdiği son durum."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.auth import require_admin
from app.db import get_db
from app.models import Device
from app.schemas import DeviceOut, DeviceUpdate

router = APIRouter(prefix="/api/devices", tags=["devices"])


@router.get("", response_model=list[DeviceOut])
def list_devices(room_id: str | None = None, db: Session = Depends(get_db)) -> list[Device]:
    query = select(Device)
    if room_id is not None:
        query = query.where(Device.room_id == room_id)
    return list(db.scalars(query.order_by(Device.room_id, Device.kind)))


@router.patch("/{device_id}", response_model=DeviceOut, dependencies=[Depends(require_admin)])
def update_device(device_id: int, changes: DeviceUpdate, db: Session = Depends(get_db)) -> Device:
    """Cihaz gücünü değiştirir (enerji hesabı bunu kullanır)."""
    device = db.get(Device, device_id)
    if device is None:
        raise HTTPException(404, "Cihaz bulunamadı")
    device.power_w = changes.power_w
    db.commit()
    return device
