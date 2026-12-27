"""Exception handlers that always render the canonical error envelope."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from oxii.core.errors import AppError, ErrorCode
from oxii.core.logging import get_logger

_logger = get_logger("oxii.errors")

_STATUS_TO_CODE: dict[int, ErrorCode] = {
    400: ErrorCode.VALIDATION_ERROR,
    401: ErrorCode.UNAUTHORIZED,
    403: ErrorCode.FORBIDDEN,
    404: ErrorCode.NOT_FOUND,
    405: ErrorCode.METHOD_NOT_ALLOWED,
    409: ErrorCode.EXECUTION_CONFLICT,
    413: ErrorCode.PAYLOAD_TOO_LARGE,
    422: ErrorCode.VALIDATION_ERROR,
    429: ErrorCode.RATE_LIMITED,
    503: ErrorCode.CONFIGURATION_ERROR,
}


def error_response(
    *,
    status_code: int,
    code: str,
    message: str,
    request_id: str,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message}, "request_id": request_id},
        headers={"x-request-id": request_id, **(headers or {})},
    )


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    request_id = _request_id(request)
    if exc.status_code >= 500:
        _logger.error(
            "app_error",
            request_id=request_id,
            error_code=exc.code.value,
            status=exc.status_code,
        )
    else:
        _logger.info(
            "request_rejected",
            request_id=request_id,
            error_code=exc.code.value,
            status=exc.status_code,
        )
    return error_response(
        status_code=exc.status_code,
        code=exc.code.value,
        message=exc.message,
        request_id=request_id,
    )


async def validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    request_id = _request_id(request)
    message = "Request validation failed"
    errors = exc.errors()
    if errors:
        first = errors[0]
        location = ".".join(str(part) for part in first.get("loc", ()) if part != "body")
        detail = str(first.get("msg", message))
        message = f"{location}: {detail}" if location else detail
        message = " ".join(message.split())[:240]
    _logger.info(
        "request_validation_failed",
        request_id=request_id,
        status=422,
        error_type="RequestValidationError",
    )
    return error_response(
        status_code=422,
        code=ErrorCode.VALIDATION_ERROR.value,
        message=message,
        request_id=request_id,
    )


async def http_exception_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    request_id = _request_id(request)
    code = _STATUS_TO_CODE.get(exc.status_code, ErrorCode.INTERNAL_ERROR)
    message = exc.detail if isinstance(exc.detail, str) else "Request failed"
    if exc.status_code >= 500:
        message = "Internal server error"
    headers: dict[str, str] = {}
    if exc.headers:
        headers.update({str(k): str(v) for k, v in exc.headers.items()})
    return error_response(
        status_code=exc.status_code,
        code=code.value,
        message=message,
        request_id=request_id,
        headers=headers,
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    request_id = _request_id(request)
    _logger.error(
        "unhandled_exception",
        request_id=request_id,
        error_type=type(exc).__name__,
        status=500,
    )
    return error_response(
        status_code=500,
        code=ErrorCode.INTERNAL_ERROR.value,
        message="Internal server error",
        request_id=request_id,
    )


def _request_id(request: Request) -> str:
    """Extract request ID from headers, falling back to a generated UUID."""
    return request.headers.get("x-request-id", "")


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, app_error_handler)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, validation_error_handler)  # type: ignore[arg-type]
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, unhandled_exception_handler)


def envelope_payload(data: Any, request_id: str) -> dict[str, Any]:
    return {"data": data, "request_id": request_id}