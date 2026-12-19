"""Karar motorunun ayarları: anahtar, varsayılan değer, açıklama ve doğrulama.

Karar motorunda sabit eşik yok; bütün eşikler `settings` tablosunda durur ve
yönetici panelinden (`PATCH /api/settings`) değiştirilir. Buradaki değerler
yalnızca ilk değerlerdir: uygulama açılırken eksik anahtarlar eklenir,
değiştirilmiş bir değerin üzerine yazılmaz (`app.seed.ensure_default_settings`).

Yeni bir eşik eklemek için buraya bir satır eklemek yeter.
"""

from dataclasses import dataclass
from typing import Annotated, Any

from pydantic import AfterValidator, BaseModel, Field, TypeAdapter

Minutes = Annotated[float, Field(ge=0, le=24 * 60, allow_inf_nan=False)]


class TierBand(BaseModel):
    """Doluluk kademesi: `min_pct` ve üstü dolulukta klima bu kademede, bu hedefte çalışır."""

    min_pct: float = Field(ge=0, le=100, allow_inf_nan=False, description="Kademenin başladığı doluluk yüzdesi")
    tier: int = Field(ge=1, le=10, description="Klima kademesi (fan/güç)")
    # Simülatörün ve klimanın kabul ettiği aralık (docs/contracts.md, 3).
    target_c: float = Field(ge=10, le=35, allow_inf_nan=False, description="Hedef sıcaklık, °C")


def _check_bands(bands: list[TierBand]) -> list[TierBand]:
    if not bands:
        raise ValueError("en az bir kademe olmalı")
    if bands[0].min_pct != 0:
        raise ValueError("ilk kademe %0'dan başlamalı")
    for previous, current in zip(bands, bands[1:]):
        if current.min_pct <= previous.min_pct:
            raise ValueError("kademeler doluluk yüzdesine göre artan sırada olmalı ve aynı yüzde iki kez kullanılmamalı")
    return bands


TierList = Annotated[list[TierBand], AfterValidator(_check_bands)]


@dataclass(frozen=True)
class SettingSpec:
    default: Any
    description: str
    adapter: TypeAdapter

    def validate(self, value: Any) -> Any:
        """Doğrulanmış, JSON'a yazılabilir değer; geçersizse pydantic.ValidationError."""
        return self.adapter.dump_python(self.adapter.validate_python(value), mode="json")


SETTINGS_CATALOG: dict[str, SettingSpec] = {
    "light_off_after_min": SettingSpec(
        10, "Sınıf bu kadar dakika kesintisiz boş kalırsa ışık kapatılır", TypeAdapter(Minutes)
    ),
    "ac_off_after_min": SettingSpec(
        15, "Sınıf bu kadar dakika kesintisiz boş kalırsa klima kapatılır", TypeAdapter(Minutes)
    ),
    "task_after_min": SettingSpec(
        15,
        "IoT'si olmayan sınıf bu kadar dakika boş kalırsa görevliye ışığı ve klimayı kapatma görevi verilir",
        TypeAdapter(Minutes),
    ),
    "occupancy_stale_sec": SettingSpec(
        30,
        "Bu kadar saniyedir sayı gelmiyorsa kişi sayısı 'bilinmiyor' sayılır",
        TypeAdapter(Annotated[float, Field(ge=1, le=3600, allow_inf_nan=False)]),
    ),
    "ac_tiers": SettingSpec(
        [
            {"min_pct": 0, "tier": 1, "target_c": 25},
            {"min_pct": 34, "tier": 2, "target_c": 24},
            {"min_pct": 67, "tier": 3, "target_c": 23},
        ],
        "Doluluk yüzdesine göre klima kademesi ve hedef sıcaklık; ilk kademe %0'dan başlar",
        TypeAdapter(TierList),
    ),
}
