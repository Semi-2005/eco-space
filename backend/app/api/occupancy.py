"""occupancy API uç noktaları."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import OccupancyReading, Room
from app.schemas import OccupancyIn

router = APIRouter(prefix="/api/occupancy", tags=["occupancy"])


@router.post("", status_code=status.HTTP_204_NO_CONTENT, responses={404: {"description": "Sınıf kayıtlı değil"}})
def post_occupancy(reading: OccupancyIn, db: Session = Depends(get_db)) -> Response:
    """Vision servisinden kişi sayısı alır (docs/contracts.md, 2. sözleşme)."""
    if db.get(Room, reading.room_id) is None:
        raise HTTPException(status_code=404, detail=f"Sınıf kayıtlı değil: {reading.room_id}")
    db.add(OccupancyReading(room_id=reading.room_id, count=reading.count, ts=reading.ts))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
