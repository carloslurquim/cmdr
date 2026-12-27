"""The generic callable ``Command`` wrapper."""

from __future__ import annotations

import contextlib
import functools
import inspect
from collections.abc import Callable, Iterable
from typing import Any

from cmdr.errors import CommandValidationError, InvalidMetadataError
from cmdr.introspection import (
    ParameterInfo,
    parameters_from_signature,
    signature_of,
)
from cmdr.metadata import CommandMetadata
from cmdr.types import P, R

__all__ = ["AnyCommand", "Command", "build_command"]


def _str_attribute(func: object, attribute: str) -> str:
    value = getattr(func, attribute, "")
    return value if isinstance(value, str) else ""


def _coerce_str_tuple(value: Iterable[str], label: str) -> tuple[str, ...]:
    if isinstance(value, (str, bytes)):
        raise InvalidMetadataError(
            f"Command {label} must be an iterable of strings, not a single string."
        )
    try:
        return tuple(value)
    except TypeError:
        raise InvalidMetadataError(
            f"Command {label} must be an iterable of strings, got "
            f"{type(value).__name__}."
        ) from None


class Command[**P, R]:
    """A callable command wrapping a function with immutable metadata.

    Calling a command delegates to the original function with the original
    arguments. Exceptions raised by the function propagate unchanged.
    Calling a command wrapping an ``async def`` function returns the
    coroutine produced by that function; no event loop is managed here.

    Useful function attributes (``__name__``, ``__qualname__``,
    ``__module__``, ``__doc__``, and ``__dict__`` contents) are copied from
    the wrapped function where available, and ``__wrapped__`` points at the
    original function.

    Raises ``CommandValidationError`` (chaining the original error) when
    the callable's signature cannot be inspected, for example for some
    builtin types or a malformed ``__signature__`` attribute.
    """

    __slots__ = (
        "__dict__",
        "__signature__",
        "__wrapped__",
        "_func",
        "_metadata",
        "_parameters",
        "_return_annotation",
    )

    _func: Callable[P, R]
    _metadata: CommandMetadata
    _parameters: tuple[ParameterInfo, ...]
    _return_annotation: object
    __signature__: inspect.Signature
    __wrapped__: Callable[P, R]
    __name__: str
    __qualname__: str
    __module__: str
    __doc__: str | None
    __annotations__: dict[str, Any]

    def __init__(self, func: Callable[P, R], metadata: CommandMetadata) -> None:
        """Initialize a command from a callable and its metadata."""
        self._func = func
        self._metadata = metadata
        try:
            signature = signature_of(func)
            self._parameters = parameters_from_signature(signature)
            self._return_annotation = signature.return_annotation
        except (TypeError, ValueError) as exc:
            raise CommandValidationError(
                f"Cannot inspect the signature of {func!r}: {exc}"
            ) from exc
        # Defaults first: callables without the standard function
        # attributes (e.g. functools.partial) keep these fallbacks, and
        # update_wrapper overwrites them where the attributes exist.
        self.__name__ = _str_attribute(func, "__name__")
        self.__qualname__ = _str_attribute(func, "__qualname__")
        self.__module__ = _str_attribute(func, "__module__")
        raw_doc = getattr(func, "__doc__", None)
        self.__doc__ = raw_doc if isinstance(raw_doc, str) else None
        self.__annotations__ = {}
        with contextlib.suppress(AttributeError, TypeError, ValueError):
            functools.update_wrapper(self, func)
        self.__wrapped__ = func
        self.__signature__ = signature

    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> R:
        """Delegate the call to the wrapped function unchanged."""
        return self._func(*args, **kwargs)

    def __repr__(self) -> str:
        """Return the command representation."""
        return f"Command(name={self._metadata.name!r})"

    @property
    def func(self) -> Callable[P, R]:
        """The original wrapped callable (also available as ``__wrapped__``)."""
        return self._func

    @property
    def metadata(self) -> CommandMetadata:
        """The immutable metadata describing this command."""
        return self._metadata

    @property
    def name(self) -> str:
        """The primary command name."""
        return self._metadata.name

    @property
    def description(self) -> str:
        """The command description (``""`` when unset)."""
        return self._metadata.description

    @property
    def aliases(self) -> tuple[str, ...]:
        """Alternative names resolving to this command."""
        return self._metadata.aliases

    @property
    def tags(self) -> tuple[str, ...]:
        """The command tags."""
        return self._metadata.tags

    @property
    def group(self) -> str | None:
        """The command group label, or ``None`` when unset."""
        return self._metadata.group

    @property
    def hidden(self) -> bool:
        """Whether consumers should hide this command from listings."""
        return self._metadata.hidden

    @property
    def deprecated(self) -> bool:
        """Whether this command is deprecated."""
        return self._metadata.deprecated

    @property
    def signature(self) -> inspect.Signature:
        """The signature of the wrapped callable."""
        return self.__signature__

    @property
    def parameters(self) -> tuple[ParameterInfo, ...]:
        """Parameter information for the wrapped callable, in order."""
        return self._parameters

    @property
    def return_annotation(self) -> object:
        """The wrapped callable's return annotation, or ``Parameter.empty``."""
        return self._return_annotation

    @property
    def module(self) -> str:
        """The ``__module__`` of the wrapped callable (``""`` when absent)."""
        module = getattr(self._func, "__module__", "")
        return module if isinstance(module, str) else ""

    @property
    def qualname(self) -> str:
        """The ``__qualname__`` of the wrapped callable (``""`` when absent)."""
        qualname = getattr(self._func, "__qualname__", "")
        return qualname if isinstance(qualname, str) else ""


# Internal storage alias for registries. ``Any`` is required at this dynamic
# boundary: a registry holds commands of heterogeneous signatures.
type AnyCommand = Command[Any, Any]


def build_command(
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
    """Build a ``Command`` from a callable, without registering it.

    When ``name`` is ``None`` it is derived from ``func.__name__``.
    Raises ``InvalidMetadataError`` when no name can be derived or when
    the resulting metadata is invalid.
    """
    if not callable(func):
        raise InvalidMetadataError(
            f"Command function must be callable, got {type(func).__name__}."
        )
    if name is None:
        raw_name = getattr(func, "__name__", None)
        if not isinstance(raw_name, str) or not raw_name:
            raise InvalidMetadataError(
                "Cannot derive a command name from "
                f"{type(func).__name__!r} object without a '__name__' attribute; "
                "pass name explicitly."
            )
        name = raw_name
    metadata = CommandMetadata(
        name=name,
        description=description,
        aliases=_coerce_str_tuple(aliases, "aliases"),
        tags=_coerce_str_tuple(tags, "tags"),
        group=group,
        hidden=hidden,
        deprecated=deprecated,
    )
    return Command(func, metadata)
