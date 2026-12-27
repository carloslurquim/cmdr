"""Immutable command metadata and its validation.

Validation runs once, when metadata (and therefore a command) is created.
Invocation never re-validates metadata.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import FrozenInstanceError, dataclass
from typing import cast

from cmdr.errors import InvalidMetadataError

# Command names and aliases: start with a letter or underscore, followed by
# letters, digits, underscores, or hyphens. Matching is case-sensitive.
_NAME_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*$")

# Tags and groups additionally allow dots and a leading digit.
_TAG_PATTERN = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.\-]*$")


def _validate_name(value: object, label: str) -> str:
    if not isinstance(value, str):
        raise InvalidMetadataError(
            f"Command {label} must be a string, got {type(value).__name__}."
        )
    if not _NAME_PATTERN.fullmatch(value):
        raise InvalidMetadataError(
            f"Invalid command {label} {value!r}: must start with a letter or "
            "underscore and contain only letters, digits, underscores, and hyphens."
        )
    return value


def _as_object_iterable(value: object, label: str) -> Iterable[object]:
    if isinstance(value, (str, bytes)):
        raise InvalidMetadataError(
            f"Command {label} must be an iterable of strings, not a single string."
        )
    if not isinstance(value, Iterable):
        raise InvalidMetadataError(
            f"Command {label} must be an iterable of strings, got "
            f"{type(value).__name__}."
        )
    # ``isinstance`` narrows to ``Iterable[Unknown]``; element types are
    # validated by the callers of this helper.
    return cast(Iterable[object], value)


def _validate_aliases(value: object, name: str) -> tuple[str, ...]:
    aliases = tuple(
        _validate_name(alias, "alias")
        for alias in _as_object_iterable(value, "aliases")
    )
    if len(set(aliases)) != len(aliases):
        raise InvalidMetadataError(
            f"Duplicate command aliases are not allowed: {aliases!r}."
        )
    if name in aliases:
        raise InvalidMetadataError(
            f"Command alias {name!r} duplicates the command name."
        )
    return aliases


def _validate_tags(value: object) -> tuple[str, ...]:
    tags: list[str] = []
    seen: set[str] = set()
    for tag in _as_object_iterable(value, "tags"):
        if not isinstance(tag, str) or not _TAG_PATTERN.fullmatch(tag):
            raise InvalidMetadataError(
                f"Invalid command tag {tag!r}: tags must be non-empty strings "
                "containing only letters, digits, underscores, hyphens, and dots."
            )
        if tag not in seen:
            seen.add(tag)
            tags.append(tag)
    return tuple(tags)


def _validate_description(value: object) -> str:
    if not isinstance(value, str):
        raise InvalidMetadataError(
            f"Command description must be a string, got {type(value).__name__}."
        )
    return value


def _validate_bool(value: object, label: str) -> bool:
    if not isinstance(value, bool):
        raise InvalidMetadataError(
            f"Command {label} flag must be a bool, got {type(value).__name__}."
        )
    return value


def _validate_group(value: object) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not _TAG_PATTERN.fullmatch(value):
        raise InvalidMetadataError(
            f"Invalid command group {value!r}: group must be None or a non-empty "
            "string containing only letters, digits, underscores, hyphens, and dots."
        )
    return value


@dataclass(frozen=True, slots=True)
class CommandMetadata:
    """Immutable metadata describing a single command.

    Attributes:
        name: Primary command name. Must match
            ``^[A-Za-z_][A-Za-z0-9_-]*$``. Case-sensitive.
        description: Human-readable description. Defaults to ``""``.
        aliases: Alternative names resolving to this command. Must be
            unique and must not repeat ``name``.
        tags: Free-form labels. Duplicates are removed, preserving order.
        group: Optional grouping label, or ``None`` for no group.
        hidden: Whether consumers should hide this command from listings.
        deprecated: Whether this command is deprecated.

    """

    name: str
    description: str = ""
    aliases: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()
    group: str | None = None
    hidden: bool = False
    deprecated: bool = False

    def __post_init__(self) -> None:
        """Validate and normalize metadata fields."""
        name = _validate_name(self.name, "name")
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "aliases", _validate_aliases(self.aliases, name))
        object.__setattr__(self, "tags", _validate_tags(self.tags))
        object.__setattr__(self, "description", _validate_description(self.description))
        object.__setattr__(self, "group", _validate_group(self.group))
        object.__setattr__(self, "hidden", _validate_bool(self.hidden, "hidden"))
        object.__setattr__(
            self, "deprecated", _validate_bool(self.deprecated, "deprecated")
        )

    @property
    def all_names(self) -> tuple[str, ...]:
        """The primary name followed by all aliases, in order."""
        return (self.name, *self.aliases)


# Compatibility shim: the __setattr__/__delattr__ generated for frozen
# slotted dataclasses raises a cryptic TypeError instead of
# FrozenInstanceError for unknown attributes on Python 3.12 (fixed in
# 3.13). Replacing them keeps the error type identical on all supported
# versions; FrozenInstanceError subclasses AttributeError. Construction,
# unpickling, and copying bypass __setattr__ via object.__setattr__, so
# they are unaffected. Defining the methods in the class body is not
# possible: dataclass(frozen=True) rejects __setattr__ definitions.
def _blocked_setattr(self: CommandMetadata, name: str, value: object) -> None:
    raise FrozenInstanceError(f"cannot assign to field {name!r}")


def _blocked_delattr(self: CommandMetadata, name: str) -> None:
    raise FrozenInstanceError(f"cannot delete field {name!r}")


CommandMetadata.__setattr__ = _blocked_setattr
CommandMetadata.__delattr__ = _blocked_delattr
