"""Language-neutral CareBridge shared definitions for Python consumers."""

from .contracts import ApiError
from .events import EventEnvelope
from .validation import ValidationIssue

__all__ = ["ApiError", "EventEnvelope", "ValidationIssue"]
