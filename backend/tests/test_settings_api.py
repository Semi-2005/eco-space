"""Ayarlar API'si (K2-08)."""

from app.settings_catalog import SETTINGS_CATALOG


def by_key(response):
    return {item["key"]: item for item in response.json()}


def test_list_has_every_setting_with_default_and_description(client):
    settings = by_key(client.get("/api/settings"))
    assert set(settings) == set(SETTINGS_CATALOG)
    assert settings["light_off_after_min"]["value"] == 10
    assert settings["light_off_after_min"]["default"] == 10
    assert settings["ac_tiers"]["description"]
    assert settings["ac_tiers"]["updated_at"].endswith("Z")


def test_patch_changes_several_at_once(admin):
    response = admin.patch("/api/settings", json={"light_off_after_min": 0.5, "ac_off_after_min": 1})
    assert response.status_code == 200
    settings = by_key(response)
    assert settings["light_off_after_min"]["value"] == 0.5
    assert settings["ac_off_after_min"]["value"] == 1
    assert by_key(admin.get("/api/settings"))["light_off_after_min"]["value"] == 0.5


def test_patch_tiers(admin):
    tiers = [{"min_pct": 0, "tier": 1, "target_c": 26}, {"min_pct": 50, "tier": 3, "target_c": 22}]
    response = admin.patch("/api/settings", json={"ac_tiers": tiers})
    assert response.status_code == 200
    assert by_key(response)["ac_tiers"]["value"] == [
        {"min_pct": 0.0, "tier": 1, "target_c": 26.0},
        {"min_pct": 50.0, "tier": 3, "target_c": 22.0},
    ]


def test_invalid_patch_changes_nothing(admin):
    response = admin.patch(
        "/api/settings",
        json={"light_off_after_min": 1, "ac_off_after_min": -5, "foo": 1, "ac_tiers": [{"min_pct": 5, "tier": 1, "target_c": 25}]},
    )
    assert response.status_code == 422
    errors = response.json()["detail"]["errors"]
    assert set(errors) == {"ac_off_after_min", "foo", "ac_tiers"}
    assert errors["foo"] == "bilinmeyen ayar"
    assert errors["ac_off_after_min"] == "en az 0 olmalı"
    assert errors["ac_tiers"] == "ilk kademe %0'dan başlamalı"
    assert by_key(admin.get("/api/settings"))["light_off_after_min"]["value"] == 10


def test_change_reaches_decision_without_restart(admin):
    """Kapı 20: panelden değişen eşik bir sonraki karar turunda kullanılır."""
    from datetime import timedelta

    from app.db import SessionLocal, utcnow
    from app.models import Device
    from app.seed import seed_demo_rooms
    from app.services.control import Controller
    from tests.helpers import empty_readings

    now = utcnow()
    with SessionLocal() as db:
        seed_demo_rooms(db)
        db.query(Device).filter_by(room_id="B204", kind="light").one().state = {"on": True}
        db.add_all(empty_readings("B204", now - timedelta(seconds=40), now - timedelta(seconds=1)))
        db.commit()

    controller = Controller(lambda action: True)
    assert controller.tick(now) == []  # 10 dakika dolmadı
    admin.patch("/api/settings", json={"light_off_after_min": 0.5})
    assert [(a.room_id, a.device) for a in controller.tick(now)] == [("B204", "light")]


def test_error_messages_are_turkish_and_point_at_field(admin):
    response = admin.patch("/api/settings", json={"ac_tiers": [{"min_pct": 0, "tier": "iki", "target_c": 50}], "light_off_after_min": "on"})
    errors = response.json()["detail"]["errors"]
    assert errors["ac_tiers"] == "0.tier: tam sayı olmalı; 0.target_c: en fazla 35 olmalı"
    assert errors["light_off_after_min"] == "sayı olmalı"


def test_weather_override_can_be_cleared(admin):
    assert by_key(admin.patch("/api/settings", json={"weather_override_c": 33}))["weather_override_c"]["value"] == 33
    assert by_key(admin.patch("/api/settings", json={"weather_override_c": None}))["weather_override_c"]["value"] is None
    assert admin.patch("/api/settings", json={"weather_override_c": 99}).status_code == 422
