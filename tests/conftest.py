"""Shared pytest fixtures.

The global registry is cleared around every test so tests stay
independent of execution order and never leak global state.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from cmdr import Registry, get_global_registry


@pytest.fixture(autouse=True)
def clean_global_registry() -> Iterator[None]:
    registry = get_global_registry()
    registry.clear()
    yield
    registry.clear()


@pytest.fixture
def registry() -> Registry:
    return Registry()
