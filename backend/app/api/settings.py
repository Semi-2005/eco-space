"""Ayarlar API'si (K2-08): karar motorunun bütün eşikleri.

Karar döngüsü ayarları her turda veritabanından okur; panelden yapılan
değişiklik yeniden başlatmadan bir sonraki turda (en geç `DECISION_INTERVAL_SEC`
saniye sonra) karara yansır.
"""

from typing import Any

from fastapi import APIRouter, Body, Depends, HTTPException
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.auth import require_admin
from app.db import get_db
from app.models import Setting
from app.schemas import SettingOut
from app.services.venue_names import apply_venue_names
from app.services.wording import VENUE_KEY, venue_of
from app.settings_catalog import SETTINGS_CATALOG

router = APIRouter(prefix="/api/settings", tags=["settings"])


def _all(db: Session) -> list[SettingOut]:
    settings = list(db.scalars(select(Setting).order_by(Setting.key)))
    office = venue_of({setting.key: setting.value for setting in settings}) == "office"
    result = []
    for setting in settings:
        spec = SETTINGS_CATALOG.get(setting.key)
        result.append(
            SettingOut(
                key=setting.key,
                value=setting.value,
                default=spec.default if spec else None,
                description=(office and spec and spec.office_description) or setting.description,
                updated_at=setting.updated_at,
            )
        )
    return result


# Panelde gösterilen hata metinleri Türkçe; burada olmayan türler pydantic'in metniyle kalır.
_MESSAGES = {
    "greater_than_equal": "en az {ge} olmalı",
    "greater_than": "{gt} değerinden büyük olmalı",
    "less_than_equal": "en fazla {le} olmalı",
    "less_than": "{lt} değerinden küçük olmalı",
    "float_parsing": "sayı olmalı",
    "float_type": "sayı olmalı",
    "int_parsing": "tam sayı olmalı",
    "int_type": "tam sayı olmalı",
    "int_from_float": "tam sayı olmalı",
    "finite_number": "sonlu bir sayı olmalı",
    "missing": "eksik",
    "list_type": "liste olmalı",
    "model_type": "nesne olmalı",
}


def _message(item: dict[str, Any]) -> str:
    template = _MESSAGES.get(item["type"])
    if template is None:
        return item["msg"].removeprefix("Value error, ")
    context = {key: f"{value:g}" if isinstance(value, float) else value for key, value in item.get("ctx", {}).items()}
    return template.format(**context)


def _messages(error: ValidationError) -> str:
    parts = []
    for item in error.errors():
        message = _message(item)
        location = ".".join(str(part) for part in item["loc"])
        parts.append(f"{location}: {message}" if location else message)
    return "; ".join(parts)


@router.get("", response_model=list[SettingOut])
def list_settings(db: Session = Depends(get_db)) -> list[SettingOut]:
    """Bütün ayarlar, açıklamaları ve varsayılan değerleriyle."""
    return _all(db)


@router.patch("", response_model=list[SettingOut], dependencies=[Depends(require_admin)])
def update_settings(
    changes: dict[str, Any] = Body(examples=[{"light_off_after_min": 0.5, "ac_off_after_min": 1}]),
    db: Session = Depends(get_db),
) -> list[SettingOut]:
    """Gönderilen ayarları birlikte değiştirir: biri geçersizse hiçbiri kaydedilmez (`422`).

    Yanıt bütün ayarların güncel hâlidir.
    """
    errors: dict[str, str] = {}
    validated: dict[str, Any] = {}
    for key, value in changes.items():
        spec = SETTINGS_CATALOG.get(key)
        if spec is None:
            errors[key] = "bilinmeyen ayar"
            continue
        try:
            validated[key] = spec.validate(value)
        except ValidationError as error:
            errors[key] = _messages(error)
    if errors:
        raise HTTPException(422, {"errors": errors})

    for key, value in validated.items():
        setting = db.get(Setting, key)
        if setting is None:
            setting = Setting(key=key, description=SETTINGS_CATALOG[key].description)
            db.add(setting)
        setting.value = value
    if VENUE_KEY in validated:
        apply_venue_names(db, validated[VENUE_KEY])
    db.commit()
    return _all(db)
