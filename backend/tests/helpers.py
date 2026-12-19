"""Testlerin ortak yardımcıları."""

from datetime import datetime, timedelta

from app.models import OccupancyReading


def empty_readings(room_id: str, start: datetime, end: datetime) -> list[OccupancyReading]:
    """`start` ile `end` arasında kesintisiz gelen 0 sayımları. Aralık (20 sn), bayatlık
    süresinden (30 sn) kısadır; daha seyrek sayım kameranın kapandığı anlamına gelir."""
    times = []
    while start < end:
        times.append(start)
        start += timedelta(seconds=20)
    return [OccupancyReading(room_id=room_id, count=0, ts=ts) for ts in [*times, end]]
