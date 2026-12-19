"""Ön soğutma planı API'si (K2-12): her IoT'li sınıfın sıradaki dersi için.

Karar döngüsüyle aynı hesabı (`plan_precool`) ve aynı dış sıcaklığı kullanır;
panel klimanın ne zaman, neden açılacağını buradan gösterir.
"""

from datetime import timedelta

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db, utcnow
from app.engine.precool import plan_precool
from app.models import Room
from app.schemas import PrecoolOut
from app.services.state import current_or_next_lesson, load_settings, outside_temperature

router = APIRouter(prefix="/api/precool", tags=["precool"])


@router.get("", response_model=list[PrecoolOut])
def precool_plans(request: Request, db: Session = Depends(get_db)) -> list[PrecoolOut]:
    """IoT'li sınıfların şu anki ya da sıradaki (iptal edilmemiş) dersi için plan, derse göre sıralı."""
    now = utcnow()
    settings = load_settings(db)
    weather = getattr(request.app.state, "weather", None)
    forecast = weather.temperature_at if weather is not None else None
    result = []
    for room in db.scalars(select(Room).where(Room.has_iot.is_(True)).order_by(Room.id)):
        lesson = current_or_next_lesson(db, room.id, now)
        if lesson is None:
            continue
        outside_c, source = outside_temperature(settings, forecast, lesson.starts_at)
        plan = plan_precool(outside_c, lesson.expected_count, room.capacity, lesson.is_exam, settings)
        starts = lesson.starts_at - timedelta(minutes=plan.minutes)
        result.append(
            PrecoolOut(
                room_id=room.id,
                room_name=room.name,
                lesson_id=lesson.id,
                title=lesson.title,
                starts_at=lesson.starts_at,
                is_exam=lesson.is_exam,
                expected_count=lesson.expected_count,
                precool_starts_at=starts,
                minutes=round(plan.minutes, 1),
                base_min=plan.base_min,
                temp_extra_min=plan.temp_extra_min,
                occupancy_extra_min=round(plan.occupancy_extra_min, 1),
                capped=plan.capped,
                exam_multiplier=plan.exam_multiplier,
                mode=plan.mode,
                outside_c=outside_c,
                outside_source=source,
                tier=plan.tier,
                target_c=plan.target_c,
                active=starts <= now < lesson.starts_at,
            )
        )
    return sorted(result, key=lambda p: p.starts_at)
