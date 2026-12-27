"""Tests for the Command wrapper and build_command."""

from __future__ import annotations

import asyncio
import inspect
from collections.abc import Callable, Iterable
from functools import partial
from typing import cast

import pytest

from cmdr import (
    CmdrError,
    Command,
    CommandMetadata,
    CommandValidationError,
    InvalidMetadataError,
    Registry,
    build_command,
)


def greet(name: str, punctuation: str = "!") -> str:
    """Greet someone."""
    return f"Hello, {name}{punctuation}"


_MARKER_ATTRIBUTE = "custom_marker"
setattr(greet, _MARKER_ATTRIBUTE, "marker-value")


def test_direct_invocation_positional_and_keyword() -> None:
    command = build_command(greet)
    assert command("Carlos") == "Hello, Carlos!"
    assert command("Carlos", "?") == "Hello, Carlos?"
    assert command(name="Carlos", punctuation=".") == "Hello, Carlos."


def test_metadata_properties() -> None:
    command = build_command(
        greet,
        description="Generate a greeting",
        aliases=("hi",),
        tags=("demo",),
        group="examples",
        hidden=True,
        deprecated=True,
    )
    assert command.name == "greet"
    assert command.description == "Generate a greeting"
    assert command.aliases == ("hi",)
    assert command.tags == ("demo",)
    assert command.group == "examples"
    assert command.hidden is True
    assert command.deprecated is True
    assert command.metadata.name == "greet"


def test_defaults() -> None:
    command = build_command(greet)
    assert command.description == ""
    assert command.aliases == ()
    assert command.tags == ()
    assert command.group is None
    assert command.hidden is False
    assert command.deprecated is False


def test_original_function_identity() -> None:
    command = build_command(greet)
    assert command.func is greet
    assert command.__wrapped__ is greet


def test_function_attributes_preserved() -> None:
    command = build_command(greet)
    assert command.__name__ == "greet"
    assert command.__qualname__ == "greet"
    assert command.__module__ == greet.__module__
    assert command.__doc__ == "Greet someone."
    assert getattr(command, _MARKER_ATTRIBUTE) == "marker-value"


def test_signature_property_and_inspect_signature() -> None:
    command = build_command(greet)
    expected = inspect.signature(greet)
    assert command.signature == expected
    assert inspect.signature(command) == expected


def test_introspection_properties() -> None:
    command = build_command(greet)
    parameters = command.parameters
    assert [parameter.name for parameter in parameters] == ["name", "punctuation"]
    # Annotations are strings because this module uses future annotations.
    assert parameters[0].annotation == "str"
    assert parameters[0].required is True
    assert parameters[1].required is False
    assert parameters[1].default == "!"
    assert command.return_annotation == "str"
    assert command.module == greet.__module__
    assert command.qualname == greet.__qualname__


def test_signature_is_inspected_once_and_annotation_is_cached() -> None:
    calls = 0

    class CountingCallable:
        def __call__(self) -> None:
            return None

        @property
        def __signature__(self) -> inspect.Signature:
            nonlocal calls
            calls += 1
            return inspect.Signature()

    command = build_command(CountingCallable(), name="count")
    assert calls == 1
    assert command.return_annotation is inspect.Parameter.empty
    assert command.signature == inspect.Signature()
    assert calls == 1


def test_module_and_qualname_fallbacks_for_non_string_attributes() -> None:
    class WeirdCallable:
        def __call__(self, value: int) -> int:
            return value

    weird = WeirdCallable()
    module_attribute = "__module__"
    qualname_attribute = "__qualname__"
    setattr(weird, module_attribute, 123)
    setattr(weird, qualname_attribute, 456)
    command = build_command(weird, name="weird")
    assert command.module == ""
    assert command.qualname == ""


def test_repr() -> None:
    command = build_command(greet)
    assert repr(command) == "Command(name='greet')"


def test_direct_construction_with_metadata() -> None:
    metadata = CommandMetadata(name="greet", description="Hi")
    command = Command(greet, metadata)
    assert command.metadata is metadata
    assert command("Ana") == "Hello, Ana!"


def test_explicit_name_overrides_function_name() -> None:
    command = build_command(greet, name="saludar")
    assert command.name == "saludar"


def test_callable_without_name_requires_explicit_name() -> None:
    partial_greet = partial(greet, "Carlos")
    command = build_command(partial_greet, name="partial_greet")
    assert command() == "Hello, Carlos!"
    assert command.__name__ == ""
    with pytest.raises(InvalidMetadataError, match="Cannot derive a command name"):
        build_command(partial_greet)


def test_non_callable_rejected() -> None:
    bad = cast(Callable[[], str], cast(object, 123))
    with pytest.raises(InvalidMetadataError, match="must be callable"):
        build_command(bad)


def test_single_string_aliases_rejected() -> None:
    with pytest.raises(InvalidMetadataError, match="not a single string"):
        build_command(greet, aliases="hi")
    with pytest.raises(InvalidMetadataError, match="not a single string"):
        build_command(greet, tags="demo")


def test_non_iterable_aliases_rejected() -> None:
    bad_aliases = cast(Iterable[str], cast(object, 123))
    with pytest.raises(InvalidMetadataError, match="must be an iterable"):
        build_command(greet, aliases=bad_aliases)


def test_async_command_returns_coroutine() -> None:
    async def fetch(value: int) -> int:
        return value * 2

    command = build_command(fetch)
    result = command(21)
    assert asyncio.iscoroutine(result)
    assert asyncio.run(result) == 42
    assert command.signature == inspect.signature(fetch)


def test_user_exception_propagates_unwrapped() -> None:
    def boom() -> None:
        raise ValueError("boom")

    command = build_command(boom)
    with pytest.raises(ValueError, match="boom") as exc_info:
        command()
    assert not isinstance(exc_info.value, CmdrError)


def test_signature_failure_for_builtin_is_wrapped() -> None:
    dict_callable = cast(Callable[[], object], cast(object, dict))
    with pytest.raises(
        CommandValidationError, match="Cannot inspect the signature"
    ) as exc_info:
        build_command(dict_callable, name="makedict")
    assert isinstance(exc_info.value.__cause__, ValueError)


def test_signature_failure_for_bad_signature_attribute_is_wrapped() -> None:
    def target(value: int) -> int:
        return value

    signature_attribute = "__signature__"
    setattr(target, signature_attribute, "not-a-signature")
    with pytest.raises(
        CommandValidationError, match="Cannot inspect the signature"
    ) as exc_info:
        build_command(target)
    # inspect raises ValueError on some versions, TypeError on others.
    assert isinstance(exc_info.value.__cause__, (TypeError, ValueError))


def test_signature_failure_on_direct_construction_is_wrapped() -> None:
    dict_callable = cast(Callable[[], object], cast(object, dict))
    with pytest.raises(CommandValidationError, match="Cannot inspect the signature"):
        Command(dict_callable, CommandMetadata(name="makedict"))


def test_signature_failure_via_registry_create_command_registers_nothing() -> None:
    registry = Registry()
    dict_callable = cast(Callable[[], object], cast(object, dict))
    with pytest.raises(CommandValidationError, match="Cannot inspect the signature"):
        registry.create_command(dict_callable, name="makedict")
    assert len(registry) == 0


def test_bound_method_command() -> None:
    class Service:
        def meth(self, x: int, y: int = 1) -> int:
            return x + y

    command = build_command(Service().meth)
    assert command(1) == 2
    assert command.name == "meth"
    assert [parameter.name for parameter in command.parameters] == ["x", "y"]


def test_slots_callable_instance_command() -> None:
    class Scaler:
        __slots__ = ("scale",)

        def __init__(self) -> None:
            self.scale = 3

        def __call__(self, x: int) -> int:
            return x * self.scale

    scaler = Scaler()
    command = build_command(scaler, name="scaled")
    assert command(2) == 6
    assert command.__wrapped__ is scaler
    assert command.__name__ == ""


def test_lambda_with_explicit_name() -> None:
    def make_increment() -> Callable[[int], int]:
        return lambda x: x + 1

    command = build_command(make_increment(), name="increment")
    assert command(41) == 42
    assert command.name == "increment"


def test_partial_with_bound_keyword_parameters() -> None:
    def combine(a: int, b: int = 2, *, c: str = "q") -> str:
        return f"{a}{b}{c}"

    command = build_command(partial(combine, b=9), name="combine")
    parameters = {parameter.name: parameter for parameter in command.parameters}
    assert parameters["a"].required is True
    assert parameters["b"].required is False
    assert parameters["b"].default == 9
    assert command(1) == "19q"


def test_wrong_arguments_raise_type_error() -> None:
    command = build_command(greet)
    dynamic = cast(Callable[..., str], command)
    with pytest.raises(TypeError):
        dynamic()
    with pytest.raises(TypeError):
        dynamic("Carlos", unexpected="x")
