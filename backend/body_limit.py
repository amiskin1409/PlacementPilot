"""Bound request bytes before FastAPI parses JSON or spools multipart files."""
from starlette.responses import JSONResponse


class APIBodyLimit:
    def __init__(self, app, limit=6_000_000):
        self.app = app
        self.limit = limit

    async def __call__(self, scope, receive, send):
        if (scope["type"] != "http" or not scope["path"].startswith("/api/")
                or scope["method"] not in {"PATCH", "POST", "PUT", "DELETE"}):
            return await self.app(scope, receive, send)
        headers = dict(scope["headers"])
        try:
            length = int(headers.get(b"content-length", b"0"))
            if length < 0:
                raise ValueError
        except ValueError:
            return await JSONResponse({"detail":"Invalid request length."}, status_code=400)(scope, receive, send)
        too_large = JSONResponse({"detail":"Request is too large."}, status_code=413)
        if length > self.limit:
            return await too_large(scope, receive, send)
        chunks = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            piece = message.get("body", b"")
            if len(chunks) + len(piece) > self.limit:
                return await too_large(scope, receive, send)
            chunks.extend(piece)
            if not message.get("more_body"):
                break
        pending = True

        async def replay():
            nonlocal pending
            if pending:
                pending = False
                return {"type":"http.request", "body":bytes(chunks), "more_body":False}
            return await receive()

        return await self.app(scope, replay, send)
