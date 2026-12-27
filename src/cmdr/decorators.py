"""Decorators and lookup helpers bound to the global registry."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import overload

from cmdr.command import AnyCommand, Command, build_command
from cmdr.registry import get_global_registry
from cmdr.types import P, R

__all__ = [
    "command",
    "define",
    "get_command",
    "unregister_command",
]


@overload
def define(func: Callable[P, R]) -> Command[P, R]: ...


@overload
def define(
    func: Callable[P, R],
    *,
    name: str | None = None,
    description: str = "",
    aliases: Iterable[str] = (),
    tags: Iterable[str] = (),
    group: str | None = None,
    hidden: bool = False,
    deprecated: bool = False,
) -> Command[P, R]: ...


@overload
def define(
    *,
    name: str | None = None,
    description: str = "",
    aliases: Iterable[str] = (),
    tags: Iterable[str] = (),
    group: str | None = None,
    hidden: bool = False,
    deprecated: bool = False,
) -> Callable[[Callable[P, R]], Command[P, R]]: ...


def define(
    func: Callable[P, R] | None = None,
    *,
    name: str | None = None,
    description: str = "",
    aliases: Iterable[str] = (),
    tags: Iterable[str] = (),
    group: str | None = None,
    hidden: bool = False,
    deprecated: bool = False,
) -> Command[P, R] | Callable[[Callable[P, R]], Command[P, R]]:
    """Register a function as a command in the global registry.

    Supports both bare and parameterized decoration::

        @define
        def greet(name: str) -> str: ...

        @define(description="Generate a greeting", aliases=("hi",))
        def greet(name: str) -> str: ...

    The decorated name is rebound to a ``Command`` that preserves the
    original callable signature and remains directly callable. When
    ``name`` is omitted it defaults to the function's ``__name__``.
    Registration happens at decoration time; duplicate names or aliases
    raise ``CommandAlreadyRegisteredError``.
    """
    registry = get_global_registry()
    if func is not None:
        command_obj = build_command(
            func,
            name=name,
            description=description,
            aliases=aliases,
            tags=tags,
            group=group,
            hidden=hidden,
            deprecated=deprecated,
        )
        return registry.register(command_obj)

    def decorator(decorated: Callable[P, R]) -> Command[P, R]:
        command_obj = build_command(
            decorated,
            name=name,
            description=description,
            aliases=aliases,
            tags=tags,
            group=group,
            hidden=hidden,
            deprecated=deprecated,
        )
        return registry.register(command_obj)

    return decorator


command = define
"""Alias for :func:`define`, provided for readability at call sites."""


def get_command(name: str) -> AnyCommand:
    """Return the global-registry command for a primary name or alias.

    Raises ``CommandNotFoundError`` when ``name`` is not registered.
    """
    return get_global_registry().get(name)


def unregister_command(name: str) -> AnyCommand:
    """Remove a command from the global registry by primary name or alias.

    Removes the whole command, including all of its aliases, and returns
    it. Raises ``CommandNotFoundError`` when ``name`` is not registered.
    """
    return get_global_registry().unregister(name)
