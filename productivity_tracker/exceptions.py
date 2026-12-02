"""Custom exception hierarchy for TaskPulse productivity management."""


class ProductivityError(Exception):
    """Base exception for all application errors in TaskPulse."""


class ValidationError(ProductivityError):
    """Raised when user input or task field data fails validation rules."""


class TaskNotFoundError(ProductivityError):
    """Raised when a requested task ID does not exist."""


class DuplicateTaskError(ProductivityError):
    """Raised when attempting to create or register a duplicate task ID."""


class StorageError(ProductivityError):
    """Raised when reading from or writing to JSON/CSV storage fails."""


class AnalyticsError(ProductivityError):
    """Raised when productivity analytics or chart generation cannot proceed."""
