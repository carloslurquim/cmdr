"""cmdr — a lightweight, strictly typed command registry.

Decorate functions with :func:`define` (or its alias :func:`command`) to
turn them into callable, introspectable ``Command`` objects registered in
the global registry, or use independent ``Registry`` instances directly.
"""

from __future__ import annotations

from cmdr.command import Command, build_command
from cmdr.decorators import command, define, get_command, unregister_command
from cmdr.errors import (
    CmdrError,
    CommandAlreadyRegisteredError,
    CommandNotFoundError,
    CommandValidationError,
    InvalidMetadataError,
)
from cmdr.introspection import ParameterInfo
from cmdr.metadata import CommandMetadata
from cmdr.registry import Registry, get_global_registry

__version__ = "1.1.2"

__all__ = [
    "CmdrError",
    "Command",
    "CommandAlreadyRegisteredError",
    "CommandMetadata",
    "CommandNotFoundError",
    "CommandValidationError",
    "InvalidMetadataError",
    "ParameterInfo",
    "Registry",
    "__version__",
    "build_command",
    "command",
    "define",
    "get_command",
    "get_global_registry",
    "unregister_command",
]
