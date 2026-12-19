"""API şemaları (Pydantic). Biçimler docs/contracts.md ile aynıdır."""

from datetime import UTC, datetime
from typing import Any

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
    name: str | None = Field(default=None, min_length=1, max_length=64, description="Boşsa sınıf kodu kullanılır")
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
