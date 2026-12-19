"""Ders programı API'si (K2-08)."""

import pytest

from app.db import SessionLocal
from app.seed import seed_demo_rooms

LESSON = {
    "room_id": "A101",
    "title": "Veri Yapıları",
    "starts_at": "2026-12-19T09:30:00Z",
    "ends_at": "2026-12-19T11:20:00Z",
    "expected_count": 60,
}


@pytest.fixture
def rooms(client):
    with SessionLocal() as db:
        seed_demo_rooms(db)
    return client


def test_create_and_read(rooms):
    response = rooms.post("/api/schedule", json=LESSON)
    assert response.status_code == 201
    created = response.json()
    assert created == {**LESSON, "id": created["id"], "is_exam": False, "cancelled": False}
    assert rooms.get(f"/api/schedule/{created['id']}").json() == created


def test_times_are_stored_as_utc(rooms):
    created = rooms.post("/api/schedule", json={**LESSON, "starts_at": "2026-12-19T12:30:00+03:00", "ends_at": "2026-12-19T14:20:00+03:00"}).json()
    assert created["starts_at"] == "2026-12-19T09:30:00Z"
    assert created["ends_at"] == "2026-12-19T11:20:00Z"


@pytest.mark.parametrize(
    "change",
    [
        {"ends_at": "2026-12-19T09:00:00Z"},  # bitiş başlangıçtan önce
        {"starts_at": "2026-12-19T09:30:00"},  # saat dilimi yok
        {"expected_count": -1},
        {"title": ""},
    ],
)
def test_invalid_lesson_rejected(rooms, change):
    assert rooms.post("/api/schedule", json={**LESSON, **change}).status_code == 422


def test_unknown_room(rooms):
    assert rooms.post("/api/schedule", json={**LESSON, "room_id": "Z999"}).status_code == 404


def test_list_filters_and_order(rooms):
    rooms.post("/api/schedule", json={**LESSON, "title": "Öğleden sonra", "starts_at": "2026-12-19T13:30:00Z", "ends_at": "2026-12-19T15:20:00Z"})
    rooms.post("/api/schedule", json=LESSON)
    rooms.post("/api/schedule", json={**LESSON, "room_id": "B205", "title": "Fizik"})
    rooms.post("/api/schedule", json={**LESSON, "title": "Yarın", "starts_at": "2026-12-20T09:30:00Z", "ends_at": "2026-12-20T11:20:00Z"})

    titles = lambda params: [item["title"] for item in rooms.get("/api/schedule", params=params).json()]  # noqa: E731
    assert titles({}) == ["Veri Yapıları", "Fizik", "Öğleden sonra", "Yarın"]
    assert titles({"room_id": "A101"}) == ["Veri Yapıları", "Öğleden sonra", "Yarın"]
    # Bugün 12:00'den sonra devam eden ya da başlayan A101 dersleri.
    assert titles({"room_id": "A101", "from": "2026-12-19T12:00:00Z", "to": "2026-12-20T00:00:00Z"}) == ["Öğleden sonra"]
    # 10:00'da süren ders aralıkla kesiştiği için gelir.
    assert titles({"from": "2026-12-19T10:00:00Z", "to": "2026-12-19T10:30:00Z"}) == ["Veri Yapıları", "Fizik"]


def test_patch_cancels_and_moves(rooms):
    lesson_id = rooms.post("/api/schedule", json=LESSON).json()["id"]
    response = rooms.patch(f"/api/schedule/{lesson_id}", json={"cancelled": True})
    assert response.status_code == 200
    assert response.json()["cancelled"] is True
    assert response.json()["title"] == "Veri Yapıları"

    moved = rooms.patch(f"/api/schedule/{lesson_id}", json={"room_id": "B204", "is_exam": True}).json()
    assert (moved["room_id"], moved["is_exam"], moved["cancelled"]) == ("B204", True, True)


def test_patch_validation(rooms):
    lesson_id = rooms.post("/api/schedule", json=LESSON).json()["id"]
    assert rooms.patch(f"/api/schedule/{lesson_id}", json={"ends_at": "2026-12-19T08:00:00Z"}).status_code == 422
    assert rooms.patch(f"/api/schedule/{lesson_id}", json={"title": None}).status_code == 422
    assert rooms.patch(f"/api/schedule/{lesson_id}", json={"room_id": "Z999"}).status_code == 404
    assert rooms.patch("/api/schedule/999", json={"cancelled": True}).status_code == 404
    assert rooms.get(f"/api/schedule/{lesson_id}").json()["ends_at"] == LESSON["ends_at"]


def test_delete(rooms):
    lesson_id = rooms.post("/api/schedule", json=LESSON).json()["id"]
    assert rooms.delete(f"/api/schedule/{lesson_id}").status_code == 204
    assert rooms.get(f"/api/schedule/{lesson_id}").status_code == 404
    assert rooms.delete(f"/api/schedule/{lesson_id}").status_code == 404
