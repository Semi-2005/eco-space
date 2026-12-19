"""Backend FastAPI giriş noktası.

Çalıştırma (backend/ klasöründen):
    uvicorn app.main:app --reload --port 8000
"""

import asyncio
import contextlib
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, devices, occupancy, rooms, schedule, settings as settings_api, tasks
from app.config import get_settings
from app.db import SessionLocal, check_db, init_db
from app.seed import ensure_default_settings
from app.services.control import Controller, record_device_state
from app.services.mqtt_client import MqttBridge


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    init_db()
    with SessionLocal() as db:
        ensure_default_settings(db)

    bridge = None
    loop_task = None
    if settings.background_services:
        bridge = MqttBridge(settings.mqtt_host, settings.mqtt_port, on_state=record_device_state)
        bridge.start()
        controller = Controller(
            publish=lambda action: bridge.publish_command(action.room_id, action.device, action.payload)
        )
        loop_task = asyncio.create_task(controller.run(settings.decision_interval_sec))
    app.state.mqtt = bridge
    yield
    if loop_task is not None:
        loop_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await loop_task
    if bridge is not None:
        bridge.stop()


app = FastAPI(title="smartclass backend", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(occupancy.router)
app.include_router(rooms.router)
app.include_router(settings_api.router)
app.include_router(schedule.router)
app.include_router(tasks.router)
app.include_router(devices.router)


@app.get("/api/health", tags=["system"])
def health() -> dict[str, str | bool | None]:
    """Servis, veritabanı ve MQTT bağlantısı ayakta mı (MQTT kapalıysa null)."""
    bridge = app.state.mqtt
    return {"status": "ok", "db": check_db(), "mqtt": bridge.connected if bridge else None}
