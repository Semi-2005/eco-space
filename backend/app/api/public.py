"""Girişsiz açık uçlar: panelin açılırken bilmesi gerekenler."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import VenueOut
from app.services.state import load_settings
from app.services.wording import venue_of

router = APIRouter(prefix="/api/venue", tags=["public"])


@router.get("", response_model=VenueOut)
def venue(db: Session = Depends(get_db)) -> VenueOut:
    """Sistemin kullanıldığı yer; panel metinlerini buna göre seçer (okul ya da ofis)."""
    return VenueOut(venue=venue_of(load_settings(db)))
