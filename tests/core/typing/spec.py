"""Type-level regression cases, checked by Pyright in strict mode.

The ``assert_type`` expressions below are meaningful at type-check time:
the decorated names must keep the wrapped functions' signatures, return
types must be preserved through calls, and async commands must await to
their result type. Executing :func:`_type_level_cases` at runtime only
sanity-checks that the same code runs.
"""

from __future__ import annotations

import inspect
from collections.abc import Callable
from typing import assert_type

from cmdr import Registry, command, define
from cmdr.command import build_command


@define(description="Add numbers")
def add(a: int, b: int = 1) -> str:
    return str(a + b)


@command
def greet(name: str) -> str:
    return f"Hello, {name}"


@define()
async def fetch(value: int) -> int:
    return value * 2


def _type_level_cases() -> None:
    registry = Registry()

    @registry.define(description="Multiply")
    def multiply(x: float, factor: float = 2.0) -> float:
        return x * factor

    def subtract(a: int, b: int) -> int:
        return a - b

    def divide(a: int, b: int) -> int:
        return a // b

    subtract_command = registry.create_command(subtract)
    registered = registry.register(build_command(divide))

    # Bare and parameterized decoration preserve the callable type.
    # Exact ``Command[ParamSpec, R]`` identity cannot be written as a
    # runtime type form with named parameters, so preservation is
    # verified through calls: parameter names (keyword arguments),
    # defaults (omitted arguments), and return types below.
    multiply_callable: Callable[[float, float], float] = multiply
    _ = multiply_callable
    assert_type(registered(5, 2), int)

    # Direct calls preserve argument and return types.
    assert_type(add(1), str)
    assert_type(add(1, b=2), str)
    assert_type(greet("Carlos"), str)
    assert_type(multiply(1.5), float)
    assert_type(multiply(1.5, factor=3.0), float)
    assert_type(subtract_command(5, 2), int)
    assert_type(add.signature, inspect.Signature)

    # Async commands await to the wrapped return type. The coroutine
    # function is only defined (never called) so its body is type-checked
    # without creating an un-awaited coroutine at runtime.
    async def await_cases() -> None:
        assert_type(await fetch(21), int)

    _ = await_cases


def test_type_level_cases_execute() -> None:
    _type_level_cases()
    assert add(40, b=2) == "42"
    assert greet("Carlos") == "Hello, Carlos"
