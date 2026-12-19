"""Görev API'si ve IoT'siz sınıf için görev açılması (K2-09)."""

from datetime import timedelta

from app.db import SessionLocal, utcnow
from app.models import OccupancyReading, Setting, Task
from app.seed import seed_demo_rooms
from app.services.control import Controller
from app.services.tasks import complete_task, open_tasks


def empty_c302(minutes):
    now = utcnow()
    with SessionLocal() as db:
        seed_demo_rooms(db)
        db.add(OccupancyReading(room_id="C302", count=4, ts=now - timedelta(minutes=minutes, seconds=1)))
        db.add(OccupancyReading(room_id="C302", count=0, ts=now - timedelta(minutes=minutes)))
        db.add(OccupancyReading(room_id="C302", count=0, ts=now - timedelta(seconds=1)))
        db.commit()
    return now


def test_controller_opens_one_task_for_empty_room_without_iot(client):
    now = empty_c302(minutes=16)  # task_after_min varsayılanı 15
    published = []
    controller = Controller(lambda action: published.append(action) or True)
    sent = controller.tick(now)
    assert [(a.room_id, a.device) for a in sent] == [("C302", "task")]
    assert published == []  # görev MQTT'ye gitmez

    tasks = client.get("/api/tasks", params={"status": "open"}).json()
    assert len(tasks) == 1
    assert tasks[0]["room_id"] == "C302"
    assert tasks[0]["message"] == "C302 16 dakikadır boş. Işık ve klima açıksa kapatın."
    assert tasks[0]["done_at"] is None

    # Açık görev varken ve yapıldıktan sonra aynı boş kalma döneminde yenisi açılmaz.
    assert controller.tick(now + timedelta(seconds=5)) == []
    assert client.post(f"/api/tasks/{tasks[0]['id']}/done").status_code == 200
    assert controller.tick(now + timedelta(seconds=10)) == []
    assert len(client.get("/api/tasks").json()) == 1


def test_no_task_before_wait(client):
    now = empty_c302(minutes=5)
    assert Controller(lambda action: True).tick(now) == []


def test_mark_done(client):
    with SessionLocal() as db:
        seed_demo_rooms(db)
        task = Task(room_id="C302", message="C302 20 dakikadır boş.")
        db.add(task)
        db.commit()
        task_id = task.id

    response = client.post(f"/api/tasks/{task_id}/done")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "done"
    assert body["done_at"].endswith("Z")
    # İkinci kez basmak zamanı değiştirmez (Telegram'da ve panelde birlikte basılabilir).
    assert client.post(f"/api/tasks/{task_id}/done").json()["done_at"] == body["done_at"]
    assert client.post("/api/tasks/999/done").status_code == 404


def test_list_filters_newest_first(client):
    now = utcnow()
    with SessionLocal() as db:
        seed_demo_rooms(db)
        db.add_all(
            [
                Task(room_id="C302", message="eski", created_at=now - timedelta(hours=2), status="done", done_at=now),
                Task(room_id="C302", message="yeni", created_at=now),
                Task(room_id="B204", message="başka sınıf", created_at=now - timedelta(hours=1)),
            ]
        )
        db.commit()
    messages = lambda params: [t["message"] for t in client.get("/api/tasks", params=params).json()]  # noqa: E731
    assert messages({}) == ["yeni", "başka sınıf", "eski"]
    assert messages({"status": "open"}) == ["yeni", "başka sınıf"]
    assert messages({"status": "done"}) == ["eski"]
    assert messages({"room_id": "C302", "status": "open"}) == ["yeni"]
    assert client.get("/api/tasks", params={"status": "bitti"}).status_code == 422


def test_service_helpers_for_telegram_bot(db):
    seed_demo_rooms(db)
    db.add(Task(room_id="C302", message="kapatın"))
    db.commit()
    [task] = open_tasks(db)
    assert complete_task(db, task.id).status == "done"
    assert open_tasks(db) == []
    assert complete_task(db, 999) is None


def test_task_wait_comes_from_settings(client):
    now = empty_c302(minutes=2)
    with SessionLocal() as db:
        db.get(Setting, "task_after_min").value = 1
        db.commit()
    assert [a.device for a in Controller(lambda action: True).tick(now)] == ["task"]
