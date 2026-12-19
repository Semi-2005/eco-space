"""Doluluk yüzdesinden klima kademesi ve hedef sıcaklık (K2-07).

Kademeler ayarlardaki `ac_tiers` listesinden gelir; burada sabit eşik yok.
Liste en küçük doluluk yüzdesine göre sıralıdır ve ilk elemanı %0'dan başlar:

    [{"min_pct": 0, "tier": 1, "target_c": 25},
     {"min_pct": 34, "tier": 2, "target_c": 24},
     {"min_pct": 67, "tier": 3, "target_c": 23}]

Doluluk yüzdesi `kişi sayısı / kapasite × 100`; kapasiteyi aşan sınıf en üst kademeye düşer.
Biçimin doğrulaması `app.settings_catalog` içinde, ayar kaydedilirken yapılır.
"""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Tier:
    tier: int
    target_c: float
    min_pct: float


def occupancy_pct(count: int, capacity: int) -> float:
    return count / capacity * 100


def tier_for(count: int, capacity: int, bands: list[dict[str, Any]]) -> Tier:
    """`count` kişilik, `capacity` kapasiteli sınıf için geçerli kademe."""
    pct = occupancy_pct(count, capacity)
    chosen = bands[0]
    for band in bands:
        if pct >= band["min_pct"]:
            chosen = band
    return Tier(tier=int(chosen["tier"]), target_c=float(chosen["target_c"]), min_pct=float(chosen["min_pct"]))
