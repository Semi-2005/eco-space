"""Vision servisi, FastAPI :8001.

POST /frame: kamera karesi -> kişi sayısı. Biçim docs/contracts.md içinde.
Kare yalnızca bellekte işlenir; diske yazılmaz, loglanmaz, iletilmez.

Çalıştırma (vision/ klasöründen):
    uvicorn app.main:app --port 8001
"""

import time
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Annotated

from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, StringConstraints

from .config import get_settings
from .detector import PersonCounter, decode_image
from .privacy import InMemoryBodyLimit
from .reporter import OccupancyReporter
from .smoothing import CountSmoother

RoomId = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=32)]


class FrameResult(BaseModel):
    count: int  # yumuşatılmış sayı
    raw: int  # yalnızca bu karedeki sayı


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.counter = PersonCounter()
    app.state.smoother = CountSmoother(settings.smoothing_window, settings.smoothing_max_age_sec)
    app.state.reporter = OccupancyReporter(settings.backend_url)
    yield
    await app.state.reporter.close()


app = FastAPI(title="EcoSpace Vision", lifespan=lifespan)
app.add_middleware(InMemoryBodyLimit)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health(request: Request) -> dict[str, str]:
    counter: PersonCounter = request.app.state.counter
    return {"status": "ok", "model": counter.weights.stem, "device": counter.device}


@app.post("/frame")
async def frame(
    request: Request,
    background: BackgroundTasks,
    room_id: Annotated[RoomId, Form()],
    image: Annotated[UploadFile, File()],
) -> FrameResult:
    received_at = datetime.now(UTC)
    data = await image.read()

    def count_people() -> int:
        return request.app.state.counter.count(decode_image(data))

    try:
        raw = await run_in_threadpool(count_people)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    count = request.app.state.smoother.update(room_id, raw, time.monotonic())
    # Yanıttan sonra gönderilir; backend yavaş ya da kapalıysa kamera beklemez.
    background.add_task(request.app.state.reporter.report, room_id, count, received_at)
    return FrameResult(count=count, raw=raw)
