"""ASGI middleware for request correlation, logging and body-size limits."""

from __future__ import annotations

import re
import time
import uuid
from typing import Any

import orjson
import structlog
from starlette.datastructures import QueryParams
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from oxii.core.errors import ErrorCode, PayloadTooLargeError
from oxii.core.logging import get_logger

REQUEST_ID_HEADER = "x-request-id"


def get_request_id(scope: Scope) -> str:
    state = scope.get("state")
    if isinstance(state, dict):
        value = state.get("request_id")
        if isinstance(value, str) and value:
            return value
    return str(uuid.uuid4())


def _header_value(scope: Scope, name: bytes) -> bytes | None:
    for key, value in scope.get("headers", []):
        if key.lower() == name:
            return bytes(value)
    return None


WORKSPACE_COMMAND = re.compile(
    r"/api/v1/(?:notifications/(?:requests|preferences)|approval/requests|automation-policy/requests"
    r"|approvals/[^/]+/revision|automation/policies/[^/]+/activate)"
)


async def resolve_workspace_route(scope: Scope, receive: Receive) -> tuple[Scope, Receive]:
    path = scope["path"]
    if scope["method"] == "GET" and path == "/api/v1/notifications":
        legacy = "workspace_slug" in QueryParams(scope.get("query_string", b""))
    elif scope["method"] == "POST" and WORKSPACE_COMMAND.fullmatch(path):
        chunks = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return scope, receive
            chunks.extend(message.get("body", b""))
            if not message.get("more_body"):
                break
        body = bytes(chunks)
        try:
            data = orjson.loads(body)
        except orjson.JSONDecodeError:
            data = None
        legacy = isinstance(data, dict) and "workspace_slug" in data
        sent = False
        original = receive

        async def replay() -> Message:
            nonlocal sent
            if sent:
                return await original()
            sent = True
            return {"type": "http.request", "body": body, "more_body": False}

        receive = replay
    else:
        return scope, receive
    if legacy:
        target = path.replace("/api/v1/", "/api/v1/workspace/", 1)
        scope = {**scope, "path": target, "raw_path": target.encode()}
    return scope, receive


class RequestContextMiddleware:
    """Assigns a request id, enforces body limits and logs request outcomes.

    Body limits are checked against ``Content-Length`` before the application
    runs and again while streaming chunks for requests that omit the header.
    """

    def __init__(
        self,
        app: ASGIApp,
        *,
        max_body_bytes: int,
        body_limits: dict[tuple[str, str], int] | None = None,
    ) -> None:
        self._app = app
        self._max_body_bytes = max_body_bytes
        self._body_limits = body_limits or {}
        self._logger = get_logger("oxii.request")

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return

        request_id = str(uuid.uuid4())
        state = scope.get("state")
        if not isinstance(state, dict):
            state = {}
            scope["state"] = state
        state["request_id"] = request_id

        method = str(scope.get("method", "GET"))
        path = str(scope.get("path", "/"))
        body_limit = self._body_limits.get((method, path), self._max_body_bytes)
        started = time.perf_counter()
        status_code: int | None = None

        async def send_wrapper(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = int(message["status"])
                headers = list(message.get("headers", []))
                if not any(key.lower() == b"x-request-id" for key, _ in headers):
                    headers.append((b"x-request-id", request_id.encode("ascii")))
                message = {**message, "headers": headers}
            await send(message)

        with structlog.contextvars.bound_contextvars(request_id=request_id):
            content_length_raw = _header_value(scope, b"content-length")
            if content_length_raw is not None:
                try:
                    content_length = int(content_length_raw.decode("ascii"))
                except ValueError:
                    content_length = 0
                if content_length > body_limit:
                    await self._send_too_large(send_wrapper, request_id)
                    self._log(method, path, 413, started, request_id)
                    return

            received_bytes = 0

            async def limited_receive() -> Message:
                nonlocal received_bytes
                message = await receive()
                if message["type"] == "http.request":
                    received_bytes += len(message.get("body", b""))
                    if received_bytes > body_limit:
                        raise PayloadTooLargeError()
                return message

            try:
                try:
                    routed, reader = await resolve_workspace_route(scope, limited_receive)
                except PayloadTooLargeError:
                    await self._send_too_large(send_wrapper, request_id)
                    self._log(method, path, 413, started, request_id)
                    return
                await self._app(routed, reader, send_wrapper)
            except Exception:
                if status_code is None:
                    status_code = 500
                self._log(method, path, status_code, started, request_id)
                raise
            self._log(method, path, status_code or 500, started, request_id)

    async def _send_too_large(self, send: Send, request_id: str) -> None:
        body = orjson.dumps(
            {
                "error": {
                    "code": ErrorCode.PAYLOAD_TOO_LARGE.value,
                    "message": "Request body is larger than the allowed limit",
                },
                "request_id": request_id,
            }
        )
        await send(
            {
                "type": "http.response.start",
                "status": 413,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode("ascii")),
                    (b"x-request-id", request_id.encode("ascii")),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body})

    def _log(self, method: str, path: str, status: int, started: float, request_id: str) -> None:
        duration_ms = max(0, int((time.perf_counter() - started) * 1000))
        event: dict[str, Any] = {
            "method": method,
            "path": path,
            "status": status,
            "duration_ms": duration_ms,
            "request_id": request_id,
        }
        if status >= 500:
            self._logger.error("request_completed", **event)
        elif status >= 400:
            self._logger.warning("request_completed", **event)
        else:
            self._logger.info("request_completed", **event)
