"""ORM modelleri.

Tüm zamanlar UTC saklanır (`UTCDateTime`). `room_id` sınıf kodudur
(örn. "B204") ve API, MQTT konusu ve veritabanında aynı yazılır
(bkz. docs/contracts.md).
"""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, CheckConstraint, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base, UTCDateTime, utcnow

DEVICE_KINDS = ("light", "ac")
TASK_STATUSES = ("open", "done")


class Room(Base):
    """Sınıf. IoT'si olmayan sınıfta cihaz komutu yerine görevliye görev gider."""

    __tablename__ = "rooms"

    id: Mapped[str] = mapped_column(String(16), primary_key=True)
    name: Mapped[str] = mapped_column(String(64))
    capacity: Mapped[int]
    has_iot: Mapped[bool] = mapped_column(default=True)

    devices: Mapped[list["Device"]] = relationship(
        back_populates="room", cascade="all, delete-orphan"
    )

    __table_args__ = (CheckConstraint("capacity > 0", name="ck_rooms_capacity"),)


class Device(Base):
    """Sınıftaki ışık ya da klima. `state`, cihazın MQTT `state` konusuna
    yayınladığı son JSON yüküdür (ör. {"on": true, "tier": 2, "target_c": 24});
    panel her zaman bunu gösterir, gönderilen komutu değil."""

    __tablename__ = "devices"

    id: Mapped[int] = mapped_column(primary_key=True)
    room_id: Mapped[str] = mapped_column(ForeignKey("rooms.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(8))
    # Enerji hesabı için cihaz gücü; yönetici panelinden değiştirilebilir.
    power_w: Mapped[float] = mapped_column(default=0.0)
    state: Mapped[dict[str, Any] | None] = mapped_column(JSON, default=None)
    state_ts: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)
    # Cihazın en son kapalıdan açığa geçtiği an. Boş sınıfta elle açılan ışığın
    # bekleme süresi buradan sayılır, böylece hemen geri kapanmaz.
    on_since: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)

    room: Mapped[Room] = relationship(back_populates="devices")

    __table_args__ = (
        UniqueConstraint("room_id", "kind", name="uq_devices_room_kind"),
        CheckConstraint("kind IN ('light', 'ac')", name="ck_devices_kind"),
    )


class OccupancyReading(Base):
    """Vision servisinden gelen kişi sayısı. Görüntü değil, yalnızca sayı ve zaman."""

    __tablename__ = "occupancy_readings"

    id: Mapped[int] = mapped_column(primary_key=True)
    room_id: Mapped[str] = mapped_column(ForeignKey("rooms.id", ondelete="CASCADE"))
    count: Mapped[int]
    ts: Mapped[datetime] = mapped_column(UTCDateTime)

    room: Mapped[Room] = relationship()

    __table_args__ = (
        CheckConstraint("count >= 0", name="ck_occupancy_count"),
        Index("ix_occupancy_room_ts", "room_id", "ts"),
    )


class Schedule(Base):
    """Ders programındaki bir ders ya da sınav. Beklenen kişi sayısı
    yalnızca buradan gelir (doluluk tahmini modeli kapsam dışı)."""

    __tablename__ = "schedule"

    id: Mapped[int] = mapped_column(primary_key=True)
    room_id: Mapped[str] = mapped_column(ForeignKey("rooms.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(128))
    starts_at: Mapped[datetime] = mapped_column(UTCDateTime)
    ends_at: Mapped[datetime] = mapped_column(UTCDateTime)
    expected_count: Mapped[int] = mapped_column(default=0)
    is_exam: Mapped[bool] = mapped_column(default=False)
    # İptal edilen ders için sınıf hazırlanmaz.
    cancelled: Mapped[bool] = mapped_column(default=False)

    room: Mapped[Room] = relationship()

    __table_args__ = (
        CheckConstraint("ends_at > starts_at", name="ck_schedule_order"),
        CheckConstraint("expected_count >= 0", name="ck_schedule_expected"),
        Index("ix_schedule_room_start", "room_id", "starts_at"),
    )


class Setting(Base):
    """Yönetici panelinden değiştirilen ayar. Karar motorunda sabit eşik
    yoktur: bekleme süreleri, kademeler, ön soğutma parametreleri ve enerji
    varsayımları burada anahtar → JSON değer olarak durur."""

    __tablename__ = "settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[Any] = mapped_column(JSON)
    description: Mapped[str] = mapped_column(String(256), default="")
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, onupdate=utcnow)


class Task(Base):
    """IoT'si olmayan sınıf için görevliye (Telegram üzerinden) verilen görev."""

    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    room_id: Mapped[str] = mapped_column(ForeignKey("rooms.id", ondelete="CASCADE"))
    message: Mapped[str] = mapped_column(String(512))
    status: Mapped[str] = mapped_column(String(8), default="open")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    done_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)
    # "Yapıldı" butonunun bağlı olduğu Telegram mesajı.
    telegram_message_id: Mapped[int | None] = mapped_column(default=None)

    room: Mapped[Room] = relationship()

    __table_args__ = (
        CheckConstraint("status IN ('open', 'done')", name="ck_tasks_status"),
        Index("ix_tasks_status", "status"),
    )


class AutoOff(Base):
    """Karar motorunun boş sınıfta kapattığı bir cihaz (enerji hesabı, K2-13).

    Komut gönderilince açılır; cihaz kapandığını bildirince `confirmed_at`, yeniden
    açılınca `on_again_at` yazılır. Önlenen açık kalma süresi `confirmed_at`'ten
    başlar (bkz. app/services/energy.py). Elle kapatılan cihaz burada yer almaz.
    """

    __tablename__ = "auto_offs"

    id: Mapped[int] = mapped_column(primary_key=True)
    room_id: Mapped[str] = mapped_column(ForeignKey("rooms.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(8))
    commanded_at: Mapped[datetime] = mapped_column(UTCDateTime)
    confirmed_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)
    on_again_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)
    reason: Mapped[str] = mapped_column(String(256), default="")

    room: Mapped[Room] = relationship()

    __table_args__ = (
        CheckConstraint("kind IN ('light', 'ac')", name="ck_auto_offs_kind"),
        Index("ix_auto_offs_room_kind", "room_id", "kind"),
    )
