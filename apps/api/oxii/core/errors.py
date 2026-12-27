"""Domain and transport errors with a stable error envelope."""

from __future__ import annotations

from enum import StrEnum


class ErrorCode(StrEnum):
    VALIDATION_ERROR = "VALIDATION_ERROR"
    UNAUTHORIZED = "UNAUTHORIZED"
    FORBIDDEN = "FORBIDDEN"
    NOT_FOUND = "NOT_FOUND"
    JOB_NOT_FOUND = "JOB_NOT_FOUND"
    IDEMPOTENCY_CONFLICT = "IDEMPOTENCY_CONFLICT"
    INVALID_JOB_TRANSITION = "INVALID_JOB_TRANSITION"
    RATE_LIMITED = "RATE_LIMITED"
    PAYLOAD_TOO_LARGE = "PAYLOAD_TOO_LARGE"
    AUTH_NOT_CONFIGURED = "AUTH_NOT_CONFIGURED"
    INVALID_CREDENTIALS = "INVALID_CREDENTIALS"
    INVALID_SIGNATURE = "INVALID_SIGNATURE"
    EXECUTION_CONFLICT = "EXECUTION_CONFLICT"
    DISPATCH_FAILED = "DISPATCH_FAILED"
    CONFIGURATION_ERROR = "CONFIGURATION_ERROR"
    METHOD_NOT_ALLOWED = "METHOD_NOT_ALLOWED"
    NOT_READY = "NOT_READY"
    INTERNAL_ERROR = "INTERNAL_ERROR"


class AppError(Exception):
    """Base error translated into the API error envelope."""

    def __init__(self, code: ErrorCode, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


class UnauthorizedError(AppError):
    def __init__(self, message: str = "Authentication required") -> None:
        super().__init__(ErrorCode.UNAUTHORIZED, message, 401)


class ForbiddenError(AppError):
    def __init__(self, message: str = "You are not allowed to perform this action") -> None:
        super().__init__(ErrorCode.FORBIDDEN, message, 403)


class NotFoundError(AppError):
    def __init__(self, code: ErrorCode = ErrorCode.NOT_FOUND, message: str = "Not found") -> None:
        super().__init__(code, message, 404)


class JobNotFoundError(NotFoundError):
    def __init__(self) -> None:
        super().__init__(ErrorCode.JOB_NOT_FOUND, "Job not found")


class RateLimitedError(AppError):
    def __init__(self) -> None:
        super().__init__(
            ErrorCode.RATE_LIMITED,
            "Too many job submissions. Try again shortly.",
            429,
        )


class PayloadTooLargeError(AppError):
    def __init__(self) -> None:
        super().__init__(
            ErrorCode.PAYLOAD_TOO_LARGE,
            "Request body is larger than the allowed limit",
            413,
        )


class ConfigError(AppError):
    def __init__(self, message: str) -> None:
        super().__init__(ErrorCode.CONFIGURATION_ERROR, message, 503)
