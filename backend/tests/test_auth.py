"""Yönetici girişi (K3-06) ve korunan uçlar."""

import pytest

from app.api.auth import issue_token, token_valid
from app.config import get_settings
from app.db import SessionLocal
from app.seed import seed_demo_rooms

LESSON = {"room_id": "A101", "title": "Final", "starts_at": "2026-12-20T06:00:00Z", "ends_at": "2026-12-20T08:00:00Z"}

PROTECTED = [
    ("patch", "/api/settings", {"light_off_after_min": 1}),
    ("post", "/api/schedule", LESSON),
    ("patch", "/api/schedule/1", {"cancelled": True}),
    ("delete", "/api/schedule/1", None),
    ("post", "/api/rooms", {"id": "D101", "capacity": 20}),
    ("patch", "/api/rooms/B204", {"capacity": 50}),
    ("delete", "/api/rooms/B204", None),
    ("patch", "/api/devices/1", {"power_w": 100}),
]


def test_login_and_check(client):
    assert client.get("/api/auth/check").status_code == 401
    response = client.post("/api/auth/login", json={"password": "test-sifre"})
    assert response.status_code == 200
    token = response.json()["token"]
    assert client.get("/api/auth/check", headers={"Authorization": f"Bearer {token}"}).status_code == 204


def test_wrong_password(client):
    response = client.post("/api/auth/login", json={"password": "yanlis"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Şifre yanlış"
    assert client.post("/api/auth/login", json={"password": ""}).status_code == 422


@pytest.mark.parametrize(("method", "path", "body"), PROTECTED)
def test_write_endpoints_need_login(client, method, path, body):
    with SessionLocal() as db:
        seed_demo_rooms(db)
    kwargs = {"json": body} if body is not None else {}
    assert getattr(client, method)(path, **kwargs).status_code == 401
    bad = {"Authorization": "Bearer admin.9999999999.sahte"}
    assert getattr(client, method)(path, headers=bad, **kwargs).status_code == 401


def test_read_endpoints_stay_open(client):
    for path in ["/api/rooms", "/api/settings", "/api/schedule", "/api/tasks", "/api/devices"]:
        assert client.get(path).status_code == 200


def test_token_expires_and_is_tied_to_password(monkeypatch):
    token = issue_token(now=1000).token
    assert token_valid(token, now=1001)
    assert not token_valid(token, now=1000 + 12 * 3600 + 1)
    assert not token_valid(token.replace("admin.", "admin.9", 1), now=1001)
    monkeypatch.setattr(get_settings(), "admin_password", "yeni-sifre")
    assert not token_valid(token, now=1001)  # şifre değişince eski anahtar geçmez


def test_login_disabled_without_password(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "admin_password", "")
    response = client.post("/api/auth/login", json={"password": "herhangi"})
    assert response.status_code == 503
    assert "ADMIN_PASSWORD" in response.json()["detail"]
