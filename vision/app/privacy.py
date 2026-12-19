"""Karelerin yalnızca bellekte kalmasını sağlayan istek katmanı.

Starlette'in form okuyucusu 1 MB'tan büyük dosyaları varsayılan olarak geçici
dosyaya, yani diske yazar. Telefon kareleri bu sınırı aşabildiği için bu davranış
kapatılır. Bellek dolmasın diye istek boyutu da sınırlanır.
"""

from starlette.formparsers import MultiPartParser
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

# 0: SpooledTemporaryFile boyut ne olursa olsun bellekte kalır.
MultiPartParser.spool_max_size = 0

MAX_BODY_BYTES = 10 * 1024 * 1024


class InMemoryBodyLimit:
    """İstek gövdesini bellekte toplar; sınırı aşarsa 413 döndürür."""

    def __init__(self, app: ASGIApp, max_bytes: int = MAX_BODY_BYTES) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        body = bytearray()
        more = True
        while more:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body += message.get("body", b"")
            if len(body) > self.max_bytes:
                response = JSONResponse({"detail": "Kare çok büyük"}, status_code=413)
                await response(scope, receive, send)
                return
            more = message.get("more_body", False)

        delivered = False

        async def replay() -> Message:
            nonlocal delivered
            if delivered:
                return await receive()
            delivered = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, replay, send)
