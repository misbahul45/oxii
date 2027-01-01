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
    INVALID_AUTH_TOKEN = "INVALID_AUTH_TOKEN"  # noqa: S105
    SESSION_UNAVAILABLE = "SESSION_UNAVAILABLE"
    ACCOUNT_OWNERSHIP_CONFLICT = "ACCOUNT_OWNERSHIP_CONFLICT"
    VERSION_CONFLICT = "VERSION_CONFLICT"
    WORKSPACE_UNAVAILABLE = "WORKSPACE_UNAVAILABLE"
    MEMBER_ALREADY_EXISTS = "MEMBER_ALREADY_EXISTS"
    INVITATION_CONFLICT = "INVITATION_CONFLICT"
    INVITATION_UNAVAILABLE = "INVITATION_UNAVAILABLE"
    ACTIVE_WORK_UNASSIGNED = "ACTIVE_WORK_UNASSIGNED"
    INVALID_SIGNATURE = "INVALID_SIGNATURE"
    PAYMENT_VERIFICATION_FAILED = "PAYMENT_VERIFICATION_FAILED"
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
    def __init__(self, message: str = "Too many job submissions. Try again shortly.") -> None:
        super().__init__(ErrorCode.RATE_LIMITED, message, 429)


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


class InvalidAuthTokenError(AppError):
    def __init__(self) -> None:
        super().__init__(
            ErrorCode.INVALID_AUTH_TOKEN,
            "This link is invalid, expired or already used",
            400,
        )


class SessionUnavailableError(AppError):
    def __init__(self) -> None:
        super().__init__(
            ErrorCode.SESSION_UNAVAILABLE,
            "This session is already revoked or expired",
            409,
        )


class AccountOwnershipConflictError(AppError):
    def __init__(self, message: str = "Transfer workspace ownership before deactivating") -> None:
        super().__init__(ErrorCode.ACCOUNT_OWNERSHIP_CONFLICT, message, 409)


class IdempotencyConflictError(AppError):
    def __init__(
        self, message: str = "Idempotency-Key was already used with different content"
    ) -> None:
        super().__init__(ErrorCode.IDEMPOTENCY_CONFLICT, message, 409)


class VersionConflictError(AppError):
    def __init__(
        self, message: str = "Workspace was updated by another request; reload and retry"
    ) -> None:
        super().__init__(ErrorCode.VERSION_CONFLICT, message, 409)


class WorkspaceUnavailableError(AppError):
    def __init__(
        self,
        message: str = "Workspace is unavailable or access has been revoked",
        status_code: int = 403,
    ) -> None:
        super().__init__(ErrorCode.WORKSPACE_UNAVAILABLE, message, status_code)


class MemberAlreadyExistsError(AppError):
    def __init__(self, message: str = "Recipient is already an active member") -> None:
        super().__init__(ErrorCode.MEMBER_ALREADY_EXISTS, message, 409)


class InvitationConflictError(AppError):
    def __init__(self, message: str = "A pending invitation already exists for this email") -> None:
        super().__init__(ErrorCode.INVITATION_CONFLICT, message, 409)


class InvitationUnavailableError(AppError):
    def __init__(
        self,
        message: str = "Invitation is invalid, expired, or no longer available",
        status_code: int = 404,
    ) -> None:
        super().__init__(ErrorCode.INVITATION_UNAVAILABLE, message, status_code)


class ActiveWorkUnassignedError(AppError):
    def __init__(
        self,
        message: str = "Reassign active jobs before removing this member",
    ) -> None:
        super().__init__(ErrorCode.ACTIVE_WORK_UNASSIGNED, message, 409)
