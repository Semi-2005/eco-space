"""POST /frame testleri: sahte sayaç ve sahte backend ile, GPU gerekmez."""

import json
import os
import re
import sys
from pathlib import Path

import cv2
import httpx2
import numpy as np
import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.privacy import MAX_BODY_BYTES
from app.reporter import OccupancyReporter


class FakeCounter:
    weights = Path("sahte.pt")
    device = "cpu"

    def count(self, image: np.ndarray) -> int:
        return 7


def jpeg(size: int = 64) -> bytes:
    """Rastgele gürültü: JPEG iyi sıkıştıramaz, böylece büyük dosya üretilebilir."""
    noise = np.random.default_rng(0).integers(0, 255, (size, size, 3), dtype=np.uint8)
    return cv2.imencode(".jpg", noise, [cv2.IMWRITE_JPEG_QUALITY, 95])[1].tobytes()


@pytest.fixture
def backend():
    """Gelen istekleri kaydeden sahte backend; `fail` ile kapalıymış gibi davranır."""

    class Backend:
        requests: list[httpx2.Request] = []
        status = 204
        fail = False

        def handle(self, request: httpx2.Request) -> httpx2.Response:
            self.requests.append(request)
            if self.fail:
                raise httpx2.ConnectError("kapalı")
            return httpx2.Response(self.status)

    instance = Backend()
    instance.requests = []
    return instance


@pytest.fixture
def client(monkeypatch, backend):
    monkeypatch.setattr(main, "PersonCounter", FakeCounter)
    monkeypatch.setattr(
        main,
        "OccupancyReporter",
        lambda url: OccupancyReporter(url, httpx2.MockTransport(backend.handle)),
    )
    with TestClient(main.app) as test_client:
        yield test_client


def send(client, image: bytes, room_id: str = "B204"):
    return client.post(
        "/frame",
        data={"room_id": room_id},
        files={"image": ("kare.jpg", image, "image/jpeg")},
    )


def test_sayiyi_dondurur_ve_backende_iletir(client, backend):
    response = send(client, jpeg())

    assert response.status_code == 200
    assert response.json() == {"count": 7, "raw": 7}

    (request,) = backend.requests
    assert (request.method, request.url.path) == ("POST", "/api/occupancy")
    payload = json.loads(request.content)
    assert set(payload) == {"room_id", "count", "ts"}  # yalnızca sayı ve zaman
    assert (payload["room_id"], payload["count"]) == ("B204", 7)
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", payload["ts"])


def test_count_yumusatilir_raw_yumusatilmaz(client, backend, monkeypatch):
    raws = iter([7, 7, 0])
    monkeypatch.setattr(FakeCounter, "count", lambda self, image: next(raws))
    last = [send(client, jpeg()).json() for _ in range(3)][-1]

    assert last == {"count": 7, "raw": 0}
    assert json.loads(backend.requests[-1].content)["count"] == 7  # backend'e yumuşatılmış sayı gider


@pytest.mark.parametrize("image", [b"bu bir jpeg degil", b""])
def test_cozulemeyen_goruntu_400(client, backend, image):
    assert send(client, image).status_code == 400
    assert backend.requests == []


def test_eksik_alan_422(client, backend):
    assert client.post("/frame", data={"room_id": "B204"}).status_code == 422
    assert client.post("/frame", files={"image": ("k.jpg", jpeg())}).status_code == 422
    assert send(client, jpeg(), room_id="  ").status_code == 422
    assert backend.requests == []


def test_backend_kapaliyken_de_200(client, backend):
    backend.fail = True
    assert send(client, jpeg()).json() == {"count": 7, "raw": 7}


def test_backend_hata_donerse_de_200(client, backend):
    backend.status = 404
    assert send(client, jpeg()).status_code == 200


def test_cok_buyuk_istek_413(client, backend):
    assert send(client, b"x" * (MAX_BODY_BYTES + 1)).status_code == 413
    assert backend.requests == []


_writes: list[str] | None = None


def _audit(event: str, args: tuple) -> None:
    """Python'un yazma amaçlı açtığı her dosyayı kaydeder."""
    if _writes is None or event != "open":
        return
    path, mode, flags = args
    if (isinstance(mode, str) and set(mode) & set("wax+")) or (
        isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT)
    ):
        _writes.append(str(path))


sys.addaudithook(_audit)


def test_buyuk_kare_diske_yazilmaz(client):
    """1 MB'ı aşan kare, Starlette'in varsayılan ayarında geçici dosyaya yazılırdı."""
    global _writes
    image = jpeg(1600)
    assert len(image) > 2 * 1024 * 1024

    _writes = []
    try:
        response = send(client, image)
        writes = _writes
    finally:
        _writes = None

    assert response.status_code == 200
    assert writes == []


def test_disk_denetimi_gercekten_yakaliyor(client, monkeypatch):
    """Koruma kapatılınca denetim yazmayı görmeli; yoksa üstteki test bir şey kanıtlamaz."""
    global _writes
    monkeypatch.setattr("starlette.formparsers.MultiPartParser.spool_max_size", 1024 * 1024)

    _writes = []
    try:
        send(client, jpeg(1600))
        writes = _writes
    finally:
        _writes = None

    assert writes != []
