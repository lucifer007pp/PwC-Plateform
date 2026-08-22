"""
exceptions.py
-------------
Custom exception hierarchy so callers (CLI, tests, services) can catch
specific, meaningful errors instead of generic Exception/ValueError,
and so every error carries a clear, debuggable message.
"""


class PwcPlatformError(Exception):
    """Base class for all application-specific errors."""


class ValidationError(PwcPlatformError):
    """Raised when input data fails validation rules."""


class NotFoundError(PwcPlatformError):
    """Raised when a requested record does not exist."""


class DuplicateRecordError(PwcPlatformError):
    """Raised when attempting to create a record that already exists."""


class BusinessRuleError(PwcPlatformError):
    """Raised when an operation violates a business rule
    (e.g., billing a closed engagement, over-allocating a consultant)."""


class DatabaseError(PwcPlatformError):
    """Raised when a database operation fails unexpectedly."""
