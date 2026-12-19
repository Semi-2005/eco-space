"""Kişi sayısını backend'e iletir (docs/contracts.md, 2. sözleşme).

Yalnızca sınıf kodu, sayı ve zaman gönderilir; görüntü bu modüle hiç gelmez.
"""

import logging
from datetime import UTC, datetime

import httpx2

logger = logging.getLogger("uvicorn.error")


class OccupancyReporter:
    def __init__(self, backend_url: str, transport: httpx2.AsyncBaseTransport | None = None) -> None:
        self._client = httpx2.AsyncClient(base_url=backend_url, timeout=3.0, transport=transport)
        self._last_error: str | None = None

    async def report(self, room_id: str, count: int, ts: datetime) -> None:
        """Sayıyı gönderir. Hata fırlatmaz: backend kapalıyken de sayım sürer."""
        payload = {
            "room_id": room_id,
            "count": count,
            "ts": ts.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        try:
            response = await self._client.post("/api/occupancy", json=payload)
            error = None if response.is_success else f"{room_id} için HTTP {response.status_code}"
        except httpx2.HTTPError as exc:
            error = f"ulaşılamıyor ({type(exc).__name__})"

        # Her karede aynı uyarıyı basmamak için yalnızca durum değişince yaz.
        if error != self._last_error:
            if error:
                logger.warning("Sayı backend'e iletilemedi: %s", error)
            else:
                logger.info("Backend bağlantısı düzeldi")
            self._last_error = error

    async def close(self) -> None:
        await self._client.aclose()
