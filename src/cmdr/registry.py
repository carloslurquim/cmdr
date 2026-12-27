"""Deterministic, thread-safe command registries."""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterable, Iterator
from typing import Any, cast, overload

from cmdr.command import AnyCommand, Command, build_command
from cmdr.errors import CommandAlreadyRegisteredError, CommandNotFoundError
from cmdr.types import P, R

__all__ = ["Registry", "get_global_registry"]


def _require_command(value: object) -> AnyCommand:
    """Runtime type guard for ``register()``; dynamic callers may pass anything."""
    if not isinstance(value, Command):
        raise TypeError(f"register() requires a Command, got {type(value).__name__}.")
    # ``isinstance`` against the generic class loses the type arguments.
    return cast(AnyCommand, value)


class Registry:
    """A registry mapping command names and aliases to commands.

    Behavior contract:

    - Names and aliases are case-sensitive.
    - Registration order is preserved by ``names()``, ``list()``, and
      iteration.
    - Registering a name or alias that is already taken (by a primary
      name or by an alias) raises ``CommandAlreadyRegisteredError``;
      nothing is ever overwritten implicitly.
    - ``unregister()`` accepts a primary name or an alias; either removes
      the whole command, including all of its aliases.
    - All shared state is guarded by a ``threading.RLock``. Snapshots are
      taken under the lock, and user functions are never invoked while
      the lock is held.
    """

    __slots__ = ("_aliases", "_commands", "_lock")

    def __init__(self) -> None:
        """Initialize an empty registry."""
        self._commands: dict[str, AnyCommand] = {}
        self._aliases: dict[str, str] = {}
        self._lock = threading.RLock()

    def __len__(self) -> int:
        """Return the number of registered commands (aliases excluded)."""
        with self._lock:
            return len(self._commands)

    def __contains__(self, name: str) -> bool:
        """Return whether ``name`` resolves to a command, directly or by alias."""
        with self._lock:
            return name in self._commands or name in self._aliases

    def __iter__(self) -> Iterator[str]:
        """Iterate primary command names in registration order (a snapshot)."""
        return iter(self.names())

    def __repr__(self) -> str:
        """Return the registry representation."""
        with self._lock:
            count = len(self._commands)
        return f"Registry(commands={count})"

    def _primary_name_locked(self, name: str) -> str | None:
        """Resolve a name or alias to its primary name. Caller holds the lock."""
        if name in self._commands:
            return name
        return self._aliases.get(name)

    def register(self, command: Command[P, R]) -> Command[P, R]:
        """Register ``command`` under its primary name and aliases.

        Raises ``CommandAlreadyRegisteredError`` if the primary name or
        any alias is already taken, and ``TypeError`` if ``command`` is
        not a ``Command``. Returns the registered command unchanged.
        """
        _require_command(command)
        with self._lock:
            for candidate in command.metadata.all_names:
                existing = self._primary_name_locked(candidate)
                if existing is not None:
                    raise CommandAlreadyRegisteredError(
                        f"Command name or alias {candidate!r} is already "
                        f"registered by command {existing!r}."
                    )
            self._commands[command.name] = command
            for alias in command.metadata.aliases:
                self._aliases[alias] = command.name
        return command

    def unregister(self, name: str) -> AnyCommand:
        """Remove the command resolved by ``name`` (primary name or alias).

        Removes the primary name and all aliases of that command and
        returns the removed command. Raises ``CommandNotFoundError`` when
        ``name`` does not resolve to a registered command.
        """
        with self._lock:
            primary = self._primary_name_locked(name)
            if primary is None:
                raise CommandNotFoundError(f"Command {name!r} is not registered.")
            command = self._commands.pop(primary)
            for alias in command.metadata.aliases:
                self._aliases.pop(alias, None)
        return command

    def get(self, name: str) -> AnyCommand:
        """Return the command resolved by ``name`` (primary name or alias).

        Raises ``CommandNotFoundError`` when ``name`` is not registered.
        The returned command has heterogeneous (dynamic) signature types;
        call it directly when its static type matters.
        """
        with self._lock:
            primary = self._primary_name_locked(name)
            if primary is None:
                raise CommandNotFoundError(f"Command {name!r} is not registered.")
            return self._commands[primary]

    def names(self) -> tuple[str, ...]:
        """Return primary command names in registration order."""
        with self._lock:
            return tuple(self._commands)

    def list(self) -> tuple[AnyCommand, ...]:
        """Return registered commands in registration order."""
        with self._lock:
            return tuple(self._commands.values())

    def clear(self) -> None:
        """Remove all registered commands and aliases."""
        with self._lock:
            self._commands.clear()
            self._aliases.clear()

    def create_command(
        self,
        func: Callable[P, R],
        *,
        name: str | None = None,
        description: str = "",
        aliases: Iterable[str] = (),
        tags: Iterable[str] = (),
        group: str | None = None,
        hidden: bool = False,
        deprecated: bool = False,
    ) -> Command[P, R]:
        """Create a command from ``func`` and register it in this registry.

        ``name`` defaults to ``func.__name__``. Raises the same errors as
        ``build_command`` and ``register``; on error nothing is registered.
        """
        command = build_command(
            func,
            name=name,
            description=description,
            aliases=aliases,
            tags=tags,
            group=group,
            hidden=hidden,
            deprecated=deprecated,
        )
        return self.register(command)

    @overload
    def define(self, func: Callable[P, R]) -> Command[P, R]: ...

    @overload
    def define(
        self,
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
        self,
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
        self,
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
        """Register a decorated function in this registry.

        Supports both ``@registry.define`` and ``@registry.define(...)``.
        The decorated function is replaced by its ``Command``, which
        remains directly callable with the original signature.
        """
        if func is not None:
            return self.create_command(
                func,
                name=name,
                description=description,
                aliases=aliases,
                tags=tags,
                group=group,
                hidden=hidden,
                deprecated=deprecated,
            )

        def decorator(decorated: Callable[P, R]) -> Command[P, R]:
            return self.create_command(
                decorated,
                name=name,
                description=description,
                aliases=aliases,
                tags=tags,
                group=group,
                hidden=hidden,
                deprecated=deprecated,
            )

        return decorator

    def invoke(self, name: str, /, **kwargs: Any) -> Any:
        """Resolve ``name`` (or an alias) and call it with keyword arguments.

        Argument validation is delegated to the original callable, so
        missing or unexpected arguments raise ``TypeError`` from that
        callable. Exceptions raised by the callable propagate unchanged.
        For an ``async def`` command the returned coroutine is returned
        unchanged; awaiting it is the caller's responsibility. The
        registry lock is never held while the callable runs.

        ``Any`` is used for ``kwargs`` and the return value because this
        is the dynamic, keyword-based invocation boundary.
        """
        command = self.get(name)
        return command(**kwargs)


_global_registry = Registry()


def get_global_registry() -> Registry:
    """Return the process-wide global registry singleton."""
    return _global_registry
