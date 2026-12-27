"""Shared builders for cmdr specs."""

from __future__ import annotations

from cmdr import Registry


def sample_registry() -> Registry:
    registry = Registry()

    @registry.define(description="Greet someone", aliases=("hi",), group="people")
    def greet(name: str = "Ana") -> str:
        return f"Hello, {name}"

    @registry.define(description="Add numbers", tags=("math",))
    def add(a: int, b: int = 1) -> int:
        return a + b

    @registry.define(description="Hidden helper", hidden=True)
    def helper() -> str:
        return "ok"

    return registry
