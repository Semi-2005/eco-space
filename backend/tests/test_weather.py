"""Hava durumu servisi (K2-11): ağa çıkmadan, sahte Open-Meteo yanıtıyla."""

from datetime import UTC, datetime, timedelta

import pytest

from app.services.weather import WeatherService, parse_forecast

NOW = datetime(2026, 12, 19, 10, 20, tzinfo=UTC)
RESPONSE = {
    "hourly": {
        "time": ["2026-12-19T10:00", "2026-12-19T11:00", "2026-12-19T12:00"],
        "temperature_2m": [8.5, 9.1, None],
    }
}


def test_parse_and_lookup_by_hour():
    forecast = parse_forecast(RESPONSE, NOW)
    assert forecast.temperature_at(NOW) == 8.5  # 10:20 → 10:00 tahmini
    assert forecast.temperature_at(datetime(2026, 12, 19, 14, 59, tzinfo=UTC) - timedelta(hours=3)) == 9.1  # İstanbul 13:59
    assert forecast.temperature_at(datetime(2026, 12, 19, 12, 0, tzinfo=UTC)) is None  # boş değer
    assert forecast.temperature_at(datetime(2026, 12, 25, tzinfo=UTC)) is None  # aralık dışı


@pytest.mark.parametrize("bad", [{}, {"hourly": {"time": ["2026-12-19T10:00"], "temperature_2m": [None]}}])
def test_parse_rejects_bad_response(bad):
    with pytest.raises((KeyError, ValueError)):
        parse_forecast(bad, NOW)


class FakeClock:
    def __init__(self):
        self.now = NOW

    def __call__(self):
        return self.now


def test_cache_retry_and_stale_fallback():
    clock = FakeClock()
    calls = []
    outcome = {"fail": False}

    def fetch(lat, lon):
        calls.append((lat, lon))
        if outcome["fail"]:
            raise OSError("ağ yok")
        return RESPONSE

    weather = WeatherService(41.0, 29.0, cache_minutes=30, retry_minutes=2, fetch=fetch, clock=clock)
    assert weather.temperature_at(NOW) == 8.5
    clock.now += timedelta(minutes=29)
    weather.temperature_at(NOW)
    assert len(calls) == 1  # önbellekten

    outcome["fail"] = True
    clock.now += timedelta(minutes=2)
    assert weather.temperature_at(NOW) == 8.5  # servis düştü: eski tahmin
    assert len(calls) == 2
    clock.now += timedelta(minutes=1)
    weather.temperature_at(NOW)
    assert len(calls) == 2  # 2 dakika dolmadan yeniden denenmez
    clock.now += timedelta(minutes=2)
    outcome["fail"] = False
    weather.temperature_at(NOW)
    assert len(calls) == 3
    assert calls[0] == (41.0, 29.0)


def test_no_forecast_ever_means_unknown():
    def fetch(lat, lon):
        raise OSError("ağ yok")

    assert WeatherService(41.0, 29.0, fetch=fetch, clock=FakeClock()).temperature_at(NOW) is None


def test_recovers_when_the_service_comes_back(monkeypatch):
    """Gerçek HTTP ile (K2-15): sunucu kapalıyken "bilinmiyor", açılınca kendiliğinden düzelir."""
    import json
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(RESPONSE).encode())

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_port
    server.server_close()
    monkeypatch.setattr("app.services.weather.OPEN_METEO_URL", f"http://127.0.0.1:{port}/")
    clock = FakeClock()
    weather = WeatherService(41.0, 29.0, clock=clock)
    assert weather.temperature_at(NOW) is None

    server = HTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        clock.now += timedelta(minutes=2)
        assert weather.temperature_at(NOW) == 8.5
    finally:
        server.shutdown()
        server.server_close()
