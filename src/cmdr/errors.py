"""Public exception hierarchy for cmdr."""

from __future__ import annotations


class CmdrError(Exception):
    """Base class for all exceptions raised by cmdr itself.

    Exceptions raised by user functions invoked through a command or a
    registry are never wrapped in this hierarchy; they propagate unchanged.
    """


class CommandValidationError(CmdrError, ValueError):
    """Raised when a command cannot be created or validated."""


class InvalidMetadataError(CommandValidationError):
    """Raised when command metadata is invalid.

    Examples: malformed command names or aliases, duplicate aliases, an
    alias equal to the command name, or values of the wrong type.
    """


class CommandAlreadyRegisteredError(CmdrError, ValueError):
    """Raised when registering a name or alias that is already taken."""


class CommandNotFoundError(CmdrError, LookupError):
    """Raised when a command name or alias cannot be resolved."""
