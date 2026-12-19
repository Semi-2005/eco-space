"""Haftalık rapor (K1-14): yönetim panelindeki önizleme."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.auth import require_admin
from app.db import get_db, utcnow
from app.schemas import ReportOut
from app.services.report import report_period, report_text
from app.services.state import load_settings

router = APIRouter(prefix="/api/reports", tags=["reports"], dependencies=[Depends(require_admin)])


@router.get("/weekly", response_model=ReportOut)
def weekly_report(db: Session = Depends(get_db)) -> ReportOut:
    """Son 7 günün (bugün dahil) rapor metni."""
    now = utcnow()
    return ReportOut(text=report_text(db, load_settings(db), *report_period(now, include_today=True), now))
