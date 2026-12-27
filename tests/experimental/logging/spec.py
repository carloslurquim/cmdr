"""Checks for invocation logging."""

from __future__ import annotations

import logging

import pytest

from cmdr import Registry
from cmdr.experimental.logging import LoggedRegistry


def check_success_and_failure_are_logged(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger="cmdr.test")
    registry = LoggedRegistry(logging.getLogger("cmdr.test"))

    @registry.define
    def double(value: int) -> int:
        return value * 2

    assert registry.invoke("double", value=21) == 42
    assert "Command succeeded: double" in caplog.text

    with pytest.raises(TypeError):
        registry.invoke("double")
    assert "Command failed: double" in caplog.text


def check_other_registry_methods_are_available() -> None:
    registry = LoggedRegistry(logging.getLogger("cmdr.test"))
    assert isinstance(registry, Registry)
    assert registry.names() == ()
