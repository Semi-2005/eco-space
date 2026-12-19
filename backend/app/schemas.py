"""API şemaları (Pydantic). Biçimler docs/contracts.md ile aynıdır."""

from datetime import datetime

from pydantic import AwareDatetime, BaseModel, Field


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
