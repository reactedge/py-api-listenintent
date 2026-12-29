from time import monotonic

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

BODY_LIMIT = 16 * 1024


class TrafficLimits:
    """One per-process window, applied before parsing JSON or starting an API call."""

    def __init__(self, app: ASGIApp, limit: int = 30, interval: int = 60):
        self.app = app
        self.limit = limit
        self.interval = interval
        self.counts: dict[str, int] = {}
        self.reset = monotonic() + interval

    def allowed(self, host: str) -> bool:
        now = monotonic()
        if now >= self.reset:
            self.counts.clear()
            self.reset = now + self.interval
        self.counts[host] = self.counts.get(host, 0) + 1
        return self.counts[host] <= self.limit

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request = Request(scope, receive)
        if not self.allowed(request.client.host if request.client else "unknown"):
            await JSONResponse({"error": "Trop de requêtes."}, 429)(
                scope, receive, send
            )
            return
        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > BODY_LIMIT:
                await JSONResponse({"error": "Requête trop longue."}, 413)(
                    scope, receive, send
                )
                return
            body.extend(chunk)

        delivered = False

        async def replay() -> Message:
            nonlocal delivered
            if delivered:
                return await receive()
            delivered = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, replay, send)
