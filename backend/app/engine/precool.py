"""Ön soğutma / ısıtma süresi (K2-12). Saf fonksiyon: veritabanı, ağ ve saat yok.

Süre = temel süre
     + dış sıcaklık eşiği aştıkça kademeli ek süre
     + beklenen doluluk oranıyla orantılı ek süre,
üst sınırla kesilir; sınav modunda sonuç çarpanla artırılır (sınavda sınıf hep
daha erken hazırlanır, üst sınırı da aşabilir).

Sıcaklık eki iki yönlüdür: dışarısı `precool_hot_above_c` üstündeyse soğutma,
`precool_cold_below_c` altındaysa ısıtma için. Her `precool_temp_step_c` derece
(başlanan her kademe) `precool_temp_step_min` dakika ekler. Sıcaklık bilinmiyorsa
(hava durumu alınamadı) bu ek sıfırdır.

Bütün parametreler `settings` ile gelir (app/settings_catalog.py).
"""

import math
from dataclasses import dataclass
from typing import Any, Literal

from app.engine.tiers import tier_for

Mode = Literal["soğutma", "ısıtma", "yok"]


@dataclass(frozen=True)
class PrecoolPlan:
    minutes: float  # dersten kaç dakika önce klima açılır
    base_min: float
    temp_extra_min: float
    occupancy_extra_min: float
    capped: bool  # üst sınıra takıldı mı
    exam_multiplier: float  # sınav değilse 1
    mode: Mode  # sıcaklık ekinin yönü
    outside_c: float | None
    tier: int
    target_c: float


def temperature_extra(outside_c: float | None, settings: dict[str, Any]) -> tuple[float, Mode]:
    if outside_c is None:
        return 0.0, "yok"
    hot, cold = float(settings["precool_hot_above_c"]), float(settings["precool_cold_below_c"])
    if outside_c > hot:
        excess, mode = outside_c - hot, "soğutma"
    elif outside_c < cold:
        excess, mode = cold - outside_c, "ısıtma"
    else:
        return 0.0, "yok"
    steps = math.ceil(excess / float(settings["precool_temp_step_c"]))
    return steps * float(settings["precool_temp_step_min"]), mode


def ac_direction(outside_c: float | None, target_c: float | None, settings: dict[str, Any]) -> Mode:
    """Çalışan klima ısıtıyor mu, soğutuyor mu (panelde gösterilir; karar vermez).

    Ön soğutma eşiklerinin dışında yön oradaki gibidir; aradaki ılık havada dış
    sıcaklık hedefle karşılaştırılır. Sıcaklık ya da hedef bilinmiyorsa "yok".
    """
    if outside_c is None or target_c is None:
        return "yok"
    mode = temperature_extra(outside_c, settings)[1]
    if mode != "yok" or outside_c == target_c:
        return mode
    return "soğutma" if outside_c > target_c else "ısıtma"


def plan_precool(
    outside_c: float | None,
    expected_count: int,
    capacity: int,
    is_exam: bool,
    settings: dict[str, Any],
) -> PrecoolPlan:
    base = float(settings["precool_base_min"])
    temp_extra, mode = temperature_extra(outside_c, settings)
    ratio = min(1.0, expected_count / capacity)
    occupancy_extra = ratio * float(settings["precool_occupancy_max_min"])

    raw = base + temp_extra + occupancy_extra
    cap = float(settings["precool_max_min"])
    multiplier = float(settings["precool_exam_multiplier"]) if is_exam else 1.0

    # Klima beklenen kalabalığa göre ayarlanır; sınavda bir kademe daha güçlü (en üst kademeyi aşmadan).
    bands = settings["ac_tiers"]
    tier = tier_for(expected_count, capacity, bands)
    target_c, tier_no = tier.target_c, tier.tier
    if is_exam:
        index = next(i for i, band in enumerate(bands) if float(band["min_pct"]) == tier.min_pct)
        strongest = bands[min(index + 1, len(bands) - 1)]
        tier_no, target_c = int(strongest["tier"]), float(strongest["target_c"])

    return PrecoolPlan(
        minutes=min(raw, cap) * multiplier,
        base_min=base,
        temp_extra_min=temp_extra,
        occupancy_extra_min=occupancy_extra,
        capped=raw > cap,
        exam_multiplier=multiplier,
        mode=mode,
        outside_c=outside_c,
        tier=tier_no,
        target_c=target_c,
    )
