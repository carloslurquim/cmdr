"""Invocation logging for cmdr registries."""

from __future__ import annotations

import logging
from typing import Any

from cmdr.registry import Registry

__all__ = ["LoggedRegistry"]


class LoggedRegistry(Registry):
    """Registry that logs keyword invocations through :mod:`logging`."""

    __slots__ = ("_logger",)

    def __init__(self, logger: logging.Logger) -> None:
        """Initialize a registry that writes invocation logs."""
        super().__init__()
        self._logger = logger

    def invoke(self, name: str, /, **kwargs: Any) -> Any:
        """Invoke a command and log its success or failure."""
        try:
            result = super().invoke(name, **kwargs)
        except Exception:
            self._logger.exception("Command failed: %s", name)
            raise
        self._logger.info("Command succeeded: %s", name)
        return result
