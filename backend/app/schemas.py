"""API şemaları (Pydantic). Biçimler docs/contracts.md ile aynıdır."""

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator, model_validator


class OccupancyIn(BaseModel):
    """2. sözleşme: vision → backend. Yalnızca sayı ve zaman, görüntü yok."""

    room_id: str = Field(min_length=1, max_length=16, examples=["B204"])
    count: int = Field(ge=0, examples=[12])
    ts: AwareDatetime = Field(description="Karenin vision'a ulaştığı an, UTC", examples=["2026-12-19T09:30:00Z"])


class LightState(BaseModel):
    on: bool


class AcState(BaseModel):
    on: bool
    tier: int | None = None
    target_c: float | None = None


class RoomOut(BaseModel):
    """4. sözleşme: `GET /api/rooms` elemanı."""

    id: str
    name: str
    capacity: int
    has_iot: bool
    count: int | None = Field(description="Bilinmiyorsa (kare gelmiyor) null")
    count_ts: datetime | None = Field(description="Son sayının zamanı, UTC")
    light: LightState | None = Field(description="Cihazın bildirdiği son durum; IoT yoksa ya da henüz bildirmediyse null")
    ac: AcState | None = Field(description="Cihazın bildirdiği son durum; IoT yoksa ya da henüz bildirmediyse null")
    ac_mode: Literal["ısıtma", "soğutma"] | None = Field(
        description="Açık klimanın yönü, dış sıcaklıkla hedeften hesaplanır; klima kapalıysa ya da sıcaklık bilinmiyorsa null"
    )


class SettingOut(BaseModel):
    """Yönetici panelindeki bir ayar (K2-08)."""

    key: str
    value: Any
    default: Any = Field(description="İlk değer; panelde 'varsayılana dön' için")
    description: str
    updated_at: datetime


def _to_utc(value: datetime | None) -> datetime | None:
    return value.astimezone(UTC) if value is not None else None


class ScheduleBase(BaseModel):
    title: str = Field(min_length=1, max_length=128, examples=["Veri Yapıları"])
    starts_at: AwareDatetime = Field(examples=["2026-12-19T09:30:00Z"])
    ends_at: AwareDatetime = Field(examples=["2026-12-19T11:20:00Z"])
    expected_count: int = Field(default=0, ge=0, description="Beklenen kişi sayısı (ön soğutma için)")
    is_exam: bool = False
    cancelled: bool = Field(default=False, description="İptal edilen ders için sınıf hazırlanmaz")

    _utc = field_validator("starts_at", "ends_at")(_to_utc)


class ScheduleIn(ScheduleBase):
    room_id: str = Field(min_length=1, max_length=16, examples=["A101"])

    @model_validator(mode="after")
    def _ends_after_start(self) -> "ScheduleIn":
        if self.ends_at <= self.starts_at:
            raise ValueError("ends_at, starts_at'ten sonra olmalı")
        return self


class ScheduleUpdate(BaseModel):
    """Kısmi güncelleme: yalnızca gönderilen alanlar değişir (örn. `{"cancelled": true}`)."""

    room_id: str | None = Field(default=None, min_length=1, max_length=16)
    title: str | None = Field(default=None, min_length=1, max_length=128)
    starts_at: AwareDatetime | None = None
    ends_at: AwareDatetime | None = None
    expected_count: int | None = Field(default=None, ge=0)
    is_exam: bool | None = None
    cancelled: bool | None = None

    _utc = field_validator("starts_at", "ends_at")(_to_utc)


class ScheduleOut(ScheduleBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    room_id: str
    starts_at: datetime
    ends_at: datetime


class TaskOut(BaseModel):
    """IoT'si olmayan sınıf için görevliye verilen görev (K2-09)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    room_id: str
    message: str
    status: str = Field(description='"open" ya da "done"')
    created_at: datetime
    done_at: datetime | None


# Sınıf kodu MQTT konusunda da kullanılır (smartclass/<sınıf>/...): `/`, `+`, `#` olamaz.
ROOM_ID_PATTERN = r"^[A-Za-z0-9_-]{1,16}$"


class RoomInfo(BaseModel):
    """Yönetici panelinde sınıf bilgisi (K3-05)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    capacity: int
    has_iot: bool


class RoomIn(BaseModel):
    id: str = Field(pattern=ROOM_ID_PATTERN, examples=["B206"], description="Harf, rakam, - ve _; en fazla 16 karakter")
    name: str | None = Field(default=None, min_length=1, max_length=64, description="Boşsa sınıf kodu kullanılır (ofiste \"Oda <kod>\")")
    capacity: int = Field(ge=1, le=10000)
    has_iot: bool = True
    light_w: float = Field(default=0, ge=0, le=100000, description="Işıkların toplam gücü, W")
    ac_w: float = Field(default=0, ge=0, le=100000, description="Klimanın gücü, W")


class RoomUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=64)
    capacity: int | None = Field(default=None, ge=1, le=10000)
    has_iot: bool | None = None


class DeviceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    room_id: str
    kind: str = Field(description='"light" ya da "ac"')
    power_w: float
    state: dict[str, Any] | None
    state_ts: datetime | None


class DeviceUpdate(BaseModel):
    power_w: float = Field(ge=0, le=100000, description="Cihaz gücü, W (enerji hesabı için)")


class EnergyTotals(BaseModel):
    light_hours: float = Field(description="Işığın önlenen açık kalma süresi, saat")
    ac_hours: float = Field(description="Klimanın önlenen açık kalma süresi, saat")
    kwh: float
    tl: float
    co2_kg: float


class RoomEnergy(EnergyTotals):
    room_id: str
    name: str


class EnergyAssumptions(BaseModel):
    price_tl_per_kwh: float
    co2_kg_per_kwh: float
    baseline_off_hour: int = Field(description="Sistem olmasaydı cihazın en geç kapanacağı saat (İstanbul)")
    text: str = Field(description="Panelde gösterilecek açıklama")


class EnergyOut(BaseModel):
    """Enerji paneli (K2-13, K3-08)."""

    from_: datetime = Field(alias="from")
    to: datetime
    assumptions: EnergyAssumptions
    total: EnergyTotals
    rooms: list[RoomEnergy]
    has_demo_data: bool = Field(description="Aralıkta demo için üretilmiş örnek kayıt var mı")

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)


class VenueOut(BaseModel):
    """Kullanım yeri (K1-21): metinleri, oda ve ders adlarını belirler."""

    venue: Literal["school", "office"]


class WeatherOut(BaseModel):
    """Panelin köşesindeki hava durumu (K1-20)."""

    outside_c: float | None = Field(description="Bilinmiyorsa null")
    outside_source: str = Field(description='"tahmin" (Open-Meteo), "elle" (weather_override_c) ya da "yok"')
    condition: Literal["clear", "partly", "cloudy", "fog", "rain", "snow", "storm"] | None = Field(
        description="Gökyüzü; sıcaklık elle girildiyse ya da bilinmiyorsa null"
    )
    is_day: bool | None


class ReportOut(BaseModel):
    """Haftalık Telegram raporu (K1-14)."""

    text: str


class PrecoolOut(BaseModel):
    """Bir sınıfın sıradaki dersi için ön soğutma planı (K2-12)."""

    room_id: str
    room_name: str
    lesson_id: int
    title: str
    starts_at: datetime
    is_exam: bool
    expected_count: int
    precool_starts_at: datetime = Field(description="Klimanın açılacağı an")
    minutes: float
    base_min: float
    temp_extra_min: float
    occupancy_extra_min: float
    capped: bool = Field(description="Üst sınıra takıldı mı (sınav çarpanından önce)")
    exam_multiplier: float
    mode: str = Field(description='"soğutma", "ısıtma" ya da "yok" (sıcaklık eki yok)')
    outside_c: float | None
    outside_source: str = Field(description='"tahmin" (Open-Meteo), "elle" (weather_override_c) ya da "yok"')
    tier: int
    target_c: float
    active: bool = Field(description="Şu an ön soğutma penceresinde mi")
