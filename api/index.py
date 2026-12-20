"""Vercel FastAPI adapter for Golden Hour Assistant's existing Python HTTP routes."""
from __future__ import annotations

import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi import FastAPI, Request
from fastapi.responses import Response

from server import Handler


class _Headers(dict):
    def get(self, key, default=None):
        wanted = key.lower()
        for name, value in self.items():
            if name.lower() == wanted:
                return value
        return default


class _RequestBridge:
    def __init__(self, request: Request, body: bytes):
        self.command = request.method
        self.path = request.url.path + (("?" + request.url.query) if request.url.query else "")
        self.headers = _Headers(dict(request.headers))
        self.rfile = io.BytesIO(body)
        self.wfile = io.BytesIO()
        self.client_address = (request.client.host if request.client else "127.0.0.1", 0)
        self._status = 200
        self._headers: dict[str, str] = {}

    def send_response(self, status: int, message=None):
        self._status = status

    def send_header(self, name: str, value: str):
        self._headers[name] = value

    def end_headers(self):
        pass

    def log_message(self, fmt: str, *args):
        print("  " + (fmt % args), flush=True)

    def send_json(self, status: int, data: dict):
        return Handler.send_json(self, status, data)

    def body(self) -> dict:
        return Handler.body(self)

    def serve_static(self, path: str):
        return Handler.serve_static(self, path)


app = FastAPI(title="Golden Hour Assistant")


async def dispatch(request: Request) -> Response:
    bridge = _RequestBridge(request, await request.body())
    Handler.route(bridge, request.method)
    headers = dict(bridge._headers)
    headers.pop("Content-Length", None)
    return Response(
        content=bridge.wfile.getvalue(),
        status_code=bridge._status,
        headers=headers,
    )


@app.api_route("/", methods=["GET", "POST", "DELETE"])
async def root(request: Request):
    return await dispatch(request)


@app.api_route("/{path:path}", methods=["GET", "POST", "DELETE"])
async def catch_all(request: Request):
    return await dispatch(request)
