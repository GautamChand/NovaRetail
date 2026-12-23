"""
NovaRetail — Custom Exception Hierarchy

CONCEPT: Domain Exceptions vs. HTTP Exceptions
  Services should raise domain-meaningful exceptions (NotFoundException,
  AlreadyExistsException) rather than HTTPException. That keeps business logic
  decoupled from FastAPI/HTTP, so services can also be used by CLI scripts,
  background tasks, or tests. FastAPI's global exception handler in main.py
  translates AppException into proper JSON + HTTP status codes.
"""

from typing import Any, Optional


class AppException(Exception):
    """Base application exception."""

    def __init__(
        self,
        message: str,
        code: str = "APP_ERROR",
        details: Optional[Any] = None,
    ):
        self.message = message
        self.code = code
        self.details = details
        super().__init__(message)


class NotFoundException(AppException):
    """Raised when a requested resource does not exist."""

    def __init__(self, resource: str, identifier: Any):
        super().__init__(
            message=f"{resource} with identifier '{identifier}' not found",
            code=f"{resource.upper().replace(' ', '_')}_NOT_FOUND",
        )


class AlreadyExistsException(AppException):
    """Raised when attempting to create a duplicate unique resource."""

    def __init__(self, resource: str, field: str, value: Any):
        super().__init__(
            message=f"{resource} with {field} '{value}' already exists",
            code=f"{resource.upper().replace(' ', '_')}_ALREADY_EXISTS",
        )


class ValidationException(AppException):
    """Raised when domain validation fails."""

    def __init__(self, message: str, details: Optional[Any] = None):
        super().__init__(message=message, code="VALIDATION_ERROR", details=details)


class AuthenticationException(AppException):
    """Raised when authentication fails (bad password, invalid/expired token)."""

    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message=message, code="AUTHENTICATION_FAILED")


class AuthorizationException(AppException):
    """Raised when an authenticated user lacks required role permissions."""

    def __init__(self, message: str = "Insufficient permissions"):
        super().__init__(message=message, code="INSUFFICIENT_PERMISSIONS")
