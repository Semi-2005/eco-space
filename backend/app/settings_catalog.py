"""Karar motorunun ayarları: anahtar, varsayılan değer, açıklama ve doğrulama.

Karar motorunda sabit eşik yok; bütün eşikler `settings` tablosunda durur ve
yönetici panelinden (`PATCH /api/settings`) değiştirilir. Buradaki değerler
yalnızca ilk değerlerdir: uygulama açılırken eksik anahtarlar eklenir,
değiştirilmiş bir değerin üzerine yazılmaz (`app.seed.ensure_default_settings`).

Yeni bir eşik eklemek için buraya bir satır eklemek yeter.
"""

from dataclasses import dataclass
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, BaseModel, Field, TypeAdapter

Minutes = Annotated[float, Field(ge=0, le=24 * 60, allow_inf_nan=False)]
Celsius = Annotated[float, Field(ge=-40, le=60, allow_inf_nan=False)]
Positive = Annotated[float, Field(gt=0, le=1000, allow_inf_nan=False)]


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
    # Açıklama okula özgüyse ofisteki hâli (app/services/wording.py).
    office_description: str | None = None

    def validate(self, value: Any) -> Any:
        """Doğrulanmış, JSON'a yazılabilir değer; geçersizse pydantic.ValidationError."""
        return self.adapter.dump_python(self.adapter.validate_python(value), mode="json")


SETTINGS_CATALOG: dict[str, SettingSpec] = {
    "venue_type": SettingSpec(
        "school",
        "Sistemin kullanıldığı yer: okul (sınıf, ders) ya da ofis (oda, toplantı); metinleri, oda ve ders adlarını değiştirir",
        TypeAdapter(Literal["school", "office"]),
    ),
    "light_off_after_min": SettingSpec(
        10,
        "Sınıf bu kadar dakika kesintisiz boş kalırsa ışık kapatılır",
        TypeAdapter(Minutes),
        "Oda bu kadar dakika kesintisiz boş kalırsa ışık kapatılır",
    ),
    "ac_off_after_min": SettingSpec(
        15,
        "Sınıf bu kadar dakika kesintisiz boş kalırsa klima kapatılır",
        TypeAdapter(Minutes),
        "Oda bu kadar dakika kesintisiz boş kalırsa klima kapatılır",
    ),
    "task_after_min": SettingSpec(
        15,
        "IoT'si olmayan sınıf bu kadar dakika boş kalırsa görevliye ışığı ve klimayı kapatma görevi verilir",
        TypeAdapter(Minutes),
        "IoT'si olmayan oda bu kadar dakika boş kalırsa görevliye ışığı ve klimayı kapatma görevi verilir",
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
    # --- Yöneticiye Telegram uyarıları (K1-08, app/services/telegram_bot.py) ---
    "alert_camera_min": SettingSpec(
        5,
        "Sayım yapan bir sınıftan bu kadar dakika sayı gelmezse yöneticiye uyarı gider",
        TypeAdapter(Minutes),
        "Sayım yapan bir odadan bu kadar dakika sayı gelmezse yöneticiye uyarı gider",
    ),
    "alert_task_min": SettingSpec(
        30, "Görevlinin görevi bu kadar dakika yapılmazsa yöneticiye uyarı gider", TypeAdapter(Minutes)
    ),
    # --- Haftalık Telegram raporu (K1-14, app/services/report.py) ---
    "report_weekday": SettingSpec(
        1,
        "Haftalık raporun gönderildiği gün (1 pazartesi, 7 pazar; 0 ise gönderilmez)",
        TypeAdapter(Annotated[int, Field(ge=0, le=7)]),
    ),
    "report_hour": SettingSpec(
        9, "Haftalık raporun gönderildiği saat (İstanbul)", TypeAdapter(Annotated[int, Field(ge=0, le=23)])
    ),
    # --- Ön soğutma / ısıtma (K2-12, app/engine/precool.py) ---
    "precool_base_min": SettingSpec(10, "Ön soğutmanın temel süresi, dakika", TypeAdapter(Minutes)),
    "precool_hot_above_c": SettingSpec(
        24, "Dış sıcaklık bunun üstündeyse soğutma için ek süre eklenir, °C", TypeAdapter(Celsius)
    ),
    "precool_cold_below_c": SettingSpec(
        12, "Dış sıcaklık bunun altındaysa ısıtma için ek süre eklenir, °C", TypeAdapter(Celsius)
    ),
    "precool_temp_step_c": SettingSpec(
        2, "Eşikten her bu kadar derece (başlanan her kademe) ek süre getirir, °C", TypeAdapter(Positive)
    ),
    "precool_temp_step_min": SettingSpec(5, "Her sıcaklık kademesinin eklediği süre, dakika", TypeAdapter(Minutes)),
    "precool_occupancy_max_min": SettingSpec(
        10,
        "Sınıf tam dolu beklenirse eklenen süre, dakika (doluluk oranıyla orantılı)",
        TypeAdapter(Minutes),
        "Oda tam dolu beklenirse eklenen süre, dakika (doluluk oranıyla orantılı)",
    ),
    "precool_max_min": SettingSpec(
        45,
        "Ön soğutma süresinin üst sınırı (sınav çarpanından önce), dakika",
        TypeAdapter(Minutes),
        "Ön soğutma süresinin üst sınırı (önemli toplantı çarpanından önce), dakika",
    ),
    "precool_exam_multiplier": SettingSpec(
        1.5,
        "Sınavda süre bu çarpanla uzar ve klima bir kademe güçlü çalışır",
        TypeAdapter(Annotated[float, Field(ge=1, le=5, allow_inf_nan=False)]),
        "Önemli toplantıda süre bu çarpanla uzar ve klima bir kademe güçlü çalışır",
    ),
    "weather_override_c": SettingSpec(
        None,
        "Demo için elle dış sıcaklık, °C; boşsa (null) Open-Meteo tahmini kullanılır",
        TypeAdapter(Celsius | None),
    ),
    # --- Enerji hesabı (K2-13, app/services/energy.py). Değerler yer tutucudur, kaynağıyla güncellenmeli ---
    "energy_price_tl_per_kwh": SettingSpec(
        3.0, "Elektrik birim fiyatı, TL/kWh (yer tutucu)", TypeAdapter(Annotated[float, Field(ge=0, le=1000, allow_inf_nan=False)])
    ),
    "energy_co2_kg_per_kwh": SettingSpec(
        0.44, "Şebeke emisyon faktörü, kg CO₂/kWh (yer tutucu)", TypeAdapter(Annotated[float, Field(ge=0, le=5, allow_inf_nan=False)])
    ),
    "energy_baseline_off_hour": SettingSpec(
        18,
        "Sistem olmasaydı açık kalan cihazın en geç kapatılacağı saat (İstanbul); önlenen süre bu saatte biter",
        TypeAdapter(Annotated[int, Field(ge=0, le=24)]),
    ),
}
