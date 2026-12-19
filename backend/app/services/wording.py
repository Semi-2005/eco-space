"""Kullanım yerine göre metin: aynı sistem okulda "sınıf, ders", ofiste "oda, toplantı" der.

Yer, yönetim panelinden seçilir (`venue_type` ayarı) ve yalnızca görünen metinleri değiştirir; karar
motoru, API alanları ve sınıf kodları aynıdır. Oda ve toplantı adları: venue_names.py. Türkçe ekler kelimeye göre değiştiği için kelime
değiştirilmez, her cümlenin iki hâli yan yana yazılır: `say("Boş sınıflar", "Boş odalar")`.
Panelin kendi metinleri frontend/src/i18n.ts ile aynı mantığı kullanır.
"""

from collections.abc import Callable
from typing import Any, Literal

Venue = Literal["school", "office"]
VENUE_KEY = "venue_type"

Say = Callable[[str, str], str]


def venue_of(settings: dict[str, Any]) -> Venue:
    return "office" if settings.get(VENUE_KEY) == "office" else "school"


def wording(settings: dict[str, Any]) -> Say:
    office = venue_of(settings) == "office"
    return lambda school_text, office_text: office_text if office else school_text
