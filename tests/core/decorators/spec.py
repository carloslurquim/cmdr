"""Tests for the global decorators and lookup helpers."""

from __future__ import annotations

import asyncio
import inspect
import tomllib
from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import cast

import pytest

import cmdr
from cmdr import (
    CmdrError,
    Command,
    CommandAlreadyRegisteredError,
    CommandNotFoundError,
    CommandValidationError,
    InvalidMetadataError,
    command,
    define,
    get_command,
    get_global_registry,
    unregister_command,
)


def test_bare_define() -> None:
    @define
    def greet(name: str) -> str:
        return f"Hello, {name}"

    assert isinstance(greet, Command)
    assert greet("Carlos") == "Hello, Carlos"
    assert get_command("greet") is greet
    assert greet.name == "greet"


def test_define_with_empty_call() -> None:
    @define()
    def greet(name: str) -> str:
        return f"Hello, {name}"

    assert greet("Carlos") == "Hello, Carlos"
    assert get_global_registry().names() == ("greet",)


def test_define_with_arguments() -> None:
    @define(description="Generate a greeting", aliases=("hi",), tags=("demo",))
    def greet(name: str) -> str:
        return f"Hello, {name}"

    assert greet.description == "Generate a greeting"
    assert greet.aliases == ("hi",)
    assert greet.tags == ("demo",)
    assert get_command("hi") is greet


def test_command_alias_forms() -> None:
    @command
    def bare(name: str) -> str:
        return name

    @command(description="Parameterized")
    def parameterized(name: str) -> str:
        return name

    assert command is define
    assert get_command("bare") is bare
    assert get_command("parameterized") is parameterized


def test_decorated_signature_matches_original() -> None:
    @define
    def greet(name: str, punctuation: str = "!") -> str:
        return f"Hello, {name}{punctuation}"

    assert greet.signature == inspect.signature(greet.func)
    assert inspect.signature(greet) == inspect.signature(greet.func)
    assert greet.__wrapped__ is greet.func


def test_duplicate_global_registration_rejected() -> None:
    @define
    def greet(name: str) -> str:
        return name

    with pytest.raises(CommandAlreadyRegisteredError, match="'greet'"):

        @define
        def greet(name: str) -> str:
            return name

    assert get_command("greet") is greet


def test_invalid_metadata_at_decoration_registers_nothing() -> None:
    with pytest.raises(InvalidMetadataError):

        @define(name="bad name!")
        def greet(name: str) -> str:
            return name

    with pytest.raises(CommandNotFoundError):
        get_command("bad name!")


def test_define_without_name_for_partial() -> None:
    def greet(name: str) -> str:
        return f"Hello, {name}"

    partial_greet: Callable[[], str] = partial(greet, "Carlos")
    with pytest.raises(InvalidMetadataError, match="Cannot derive a command name"):
        define(partial_greet)

    decorated = define(partial_greet, name="partial_greet")
    assert decorated() == "Hello, Carlos"
    assert get_command("partial_greet") is decorated


def test_define_non_callable_rejected() -> None:
    bad = cast(Callable[[], str], cast(object, 123))
    with pytest.raises(CommandValidationError, match="must be callable"):
        define(bad)


def test_define_func_with_name_kwarg() -> None:
    def plain(value: int) -> int:
        return value

    command = define(plain, name="renamed_plain")
    assert command.name == "renamed_plain"
    assert get_command("renamed_plain") is command
    with pytest.raises(CommandNotFoundError):
        get_command("plain")


def test_define_signature_failure_registers_nothing() -> None:
    dict_callable = cast(Callable[[], object], cast(object, dict))
    with pytest.raises(CommandValidationError, match="Cannot inspect the signature"):
        define(dict_callable, name="makedict")
    assert get_global_registry().names() == ()


def test_get_command_missing() -> None:
    with pytest.raises(CommandNotFoundError, match="'missing' is not registered"):
        get_command("missing")


def test_unregister_command_by_alias() -> None:
    @define(aliases=("hi",))
    def greet(name: str) -> str:
        return name

    removed = unregister_command("hi")
    assert removed is greet
    with pytest.raises(CommandNotFoundError):
        get_command("greet")


def test_unregister_command_missing() -> None:
    with pytest.raises(CommandNotFoundError, match="'missing'"):
        unregister_command("missing")


def test_global_registry_singleton() -> None:
    assert get_global_registry() is get_global_registry()


def test_async_decorated_command() -> None:
    @define
    async def fetch(value: int) -> int:
        return value * 3

    result = fetch(14)
    assert asyncio.iscoroutine(result)
    assert asyncio.run(result) == 42
    assert get_command("fetch") is fetch


def test_exception_hierarchy() -> None:
    assert issubclass(CommandNotFoundError, CmdrError)
    assert issubclass(CommandNotFoundError, LookupError)
    assert issubclass(CommandAlreadyRegisteredError, CmdrError)
    assert issubclass(CommandAlreadyRegisteredError, ValueError)
    assert issubclass(CommandValidationError, CmdrError)
    assert issubclass(CommandValidationError, ValueError)
    assert issubclass(InvalidMetadataError, CommandValidationError)


def test_public_api_exports() -> None:
    expected = {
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
    }
    assert set(cmdr.__all__) == expected
    for name in expected:
        assert hasattr(cmdr, name)
    root = Path(__file__).resolve().parents[3]
    with (root / "pyproject.toml").open("rb") as stream:
        assert cmdr.__version__ == tomllib.load(stream)["project"]["version"]
