"""Vision servisi, FastAPI :8001.

POST /frame (kamera karesi -> kişi sayısı) 2-8. saat bloğunda eklenecek;
biçimi docs/contracts.md içinde.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request

from .detector import PersonCounter


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.counter = PersonCounter()
    yield


app = FastAPI(title="EcoSpace Vision", lifespan=lifespan)


@app.get("/health")
def health(request: Request) -> dict[str, str]:
    counter: PersonCounter = request.app.state.counter
    return {"status": "ok", "model": counter.weights.stem, "device": counter.device}
