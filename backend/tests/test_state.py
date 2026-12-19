"""Sınıf durumunun veritabanından çıkarılması: sayı, bayatlık, ne zamandır boş."""

from datetime import UTC, datetime, timedelta

from app.models import OccupancyReading, Room
from app.services.state import room_occupancy

NOW = datetime(2026, 12, 19, 10, 0, tzinfo=UTC)
SETTINGS = {"occupancy_stale_sec": 30}


def add_readings(db, *pairs):
    """pairs: (kaç saniye önce, sayı)"""
    db.add(Room(id="B204", name="B204", capacity=40))
    for seconds_ago, count in pairs:
        db.add(OccupancyReading(room_id="B204", count=count, ts=NOW - timedelta(seconds=seconds_ago)))
    db.commit()


def test_no_readings_is_unknown(db):
    db.add(Room(id="B204", name="B204", capacity=40))
    db.commit()
    occ = room_occupancy(db, "B204", SETTINGS, NOW)
    assert (occ.count, occ.count_ts, occ.empty_since) == (None, None, None)


def test_occupied_has_no_empty_since(db):
    add_readings(db, (10, 0), (4, 5), (2, 3))
    occ = room_occupancy(db, "B204", SETTINGS, NOW)
    assert occ.count == 3
    assert occ.empty_since is None


def test_empty_since_is_first_zero_after_last_busy(db):
    add_readings(db, (20, 0), (16, 4), (12, 0), (8, 0), (4, 0))
    occ = room_occupancy(db, "B204", SETTINGS, NOW)
    assert occ.count == 0
    assert occ.empty_since == NOW - timedelta(seconds=12)


def test_empty_since_without_any_busy_reading(db):
    add_readings(db, (25, 0), (5, 0))
    assert room_occupancy(db, "B204", SETTINGS, NOW).empty_since == NOW - timedelta(seconds=25)


def test_gap_without_frames_is_not_counted_as_empty(db):
    """Kamera kapalıyken ne olduğu bilinmez: boşluk, kareler yeniden gelince baştan sayılır (K1-09)."""
    add_readings(db, (3610, 0), (3600, 0), (9, 0), (5, 0), (1, 0))
    assert room_occupancy(db, "B204", SETTINGS, NOW).empty_since == NOW - timedelta(seconds=9)


def test_only_the_last_gap_matters(db):
    add_readings(db, (500, 4), (300, 0), (200, 0), (180, 0), (100, 0), (80, 0), (60, 0), (40, 0), (20, 0), (0, 0))
    assert room_occupancy(db, "B204", SETTINGS, NOW).empty_since == NOW - timedelta(seconds=100)


def test_stale_count_is_unknown(db):
    add_readings(db, (40, 0), (31, 0))
    occ = room_occupancy(db, "B204", SETTINGS, NOW)
    assert occ.count is None
    assert occ.count_ts == NOW - timedelta(seconds=31)
    assert occ.empty_since is None
