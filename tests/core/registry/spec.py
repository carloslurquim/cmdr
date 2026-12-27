"""Tests for Registry behavior, aliasing, invocation, and concurrency."""

from __future__ import annotations

import asyncio
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import cast

import pytest

from cmdr import (
    CommandAlreadyRegisteredError,
    CommandMetadata,
    CommandNotFoundError,
    InvalidMetadataError,
    Registry,
)
from cmdr.command import AnyCommand, Command, build_command


def greet(name: str) -> str:
    return f"Hello, {name}"


def add(a: int, b: int = 1) -> int:
    return a + b


def test_register_and_get_by_name_and_alias(registry: Registry) -> None:
    command = build_command(greet, aliases=("hi",))
    returned = registry.register(command)
    assert returned is command
    assert registry.get("greet") is command
    assert registry.get("hi") is command


def test_register_duplicate_name_rejected(registry: Registry) -> None:
    registry.register(build_command(greet))
    with pytest.raises(CommandAlreadyRegisteredError, match="'greet'"):
        registry.register(build_command(greet))
    assert len(registry) == 1


def test_register_alias_conflicts_rejected(registry: Registry) -> None:
    registry.register(build_command(greet, aliases=("hi",)))
    conflicting = build_command(add, aliases=("hi",))
    with pytest.raises(CommandAlreadyRegisteredError, match="'hi'"):
        registry.register(conflicting)

    name_vs_alias = build_command(add, name="hi")
    with pytest.raises(CommandAlreadyRegisteredError, match="'hi'"):
        registry.register(name_vs_alias)

    alias_vs_name = build_command(add, name="add", aliases=("greet",))
    with pytest.raises(CommandAlreadyRegisteredError, match="'greet'"):
        registry.register(alias_vs_name)


def test_failed_registration_is_atomic(registry: Registry) -> None:
    registry.register(build_command(greet, aliases=("hi",)))
    conflicting = build_command(add, aliases=("hello", "hi"))
    with pytest.raises(CommandAlreadyRegisteredError):
        registry.register(conflicting)
    assert "add" not in registry
    assert "hello" not in registry
    assert len(registry) == 1


def test_register_non_command_rejected(registry: Registry) -> None:
    bad = cast(AnyCommand, cast(object, "not-a-command"))
    with pytest.raises(TypeError, match="requires a Command"):
        registry.register(bad)


def test_get_missing_command(registry: Registry) -> None:
    with pytest.raises(CommandNotFoundError, match="'missing' is not registered"):
        registry.get("missing")


def test_unregister_by_name_and_alias(registry: Registry) -> None:
    command = build_command(greet, aliases=("hi", "hello"))
    registry.register(command)
    removed = registry.unregister("hi")
    assert removed is command
    assert len(registry) == 0
    assert "greet" not in registry
    assert "hi" not in registry
    assert "hello" not in registry

    registry.register(command)
    removed_by_name = registry.unregister("greet")
    assert removed_by_name is command
    assert len(registry) == 0


def test_unregister_missing_command(registry: Registry) -> None:
    with pytest.raises(CommandNotFoundError, match="'missing' is not registered"):
        registry.unregister("missing")


def test_reregister_after_unregister(registry: Registry) -> None:
    command = build_command(greet, aliases=("hi",))
    registry.register(command)
    registry.unregister("greet")
    registry.register(command)
    assert registry.get("hi") is command


def test_names_list_order_len_contains_iteration(registry: Registry) -> None:
    first = build_command(add)
    second = build_command(greet, aliases=("hi",))
    registry.register(first)
    registry.register(second)
    assert registry.names() == ("add", "greet")
    assert registry.list() == (first, second)
    assert len(registry) == 2
    assert "add" in registry
    assert "hi" in registry
    assert "missing" not in registry
    assert list(registry) == ["add", "greet"]


def test_empty_registry(registry: Registry) -> None:
    assert len(registry) == 0
    assert registry.names() == ()
    assert registry.list() == ()
    assert list(registry) == []
    assert repr(registry) == "Registry(commands=0)"


def test_repr_counts_commands(registry: Registry) -> None:
    registry.register(build_command(greet, aliases=("hi",)))
    assert repr(registry) == "Registry(commands=1)"


def test_returned_snapshots_are_stable(registry: Registry) -> None:
    registry.register(build_command(add))
    names_snapshot = registry.names()
    list_snapshot = registry.list()
    registry.register(build_command(greet))
    assert names_snapshot == ("add",)
    assert len(list_snapshot) == 1


def test_clear(registry: Registry) -> None:
    registry.register(build_command(greet, aliases=("hi",)))
    registry.clear()
    assert len(registry) == 0
    assert "greet" not in registry
    assert "hi" not in registry
    registry.clear()


def test_create_command_defaults_and_metadata(registry: Registry) -> None:
    command = registry.create_command(
        greet, description="Greet", aliases=("hi",), tags=("demo",), group="examples"
    )
    assert command.name == "greet"
    assert command.description == "Greet"
    assert registry.get("hi") is command


def test_create_command_explicit_name(registry: Registry) -> None:
    command = registry.create_command(add, name="sum")
    assert command.name == "sum"
    assert registry.get("sum") is command


def test_create_command_invalid_metadata_registers_nothing(
    registry: Registry,
) -> None:
    with pytest.raises(InvalidMetadataError):
        registry.create_command(add, name="bad name")
    assert len(registry) == 0


def test_create_command_duplicate_rejected(registry: Registry) -> None:
    registry.create_command(add)
    with pytest.raises(CommandAlreadyRegisteredError):
        registry.create_command(add)


def test_registry_define_bare_and_parameterized(registry: Registry) -> None:
    @registry.define
    def local_add(a: int, b: int = 1) -> int:
        return a + b

    assert local_add(2) == 3
    assert registry.get("local_add") is local_add

    @registry.define(description="Greet", aliases=("hi",))
    def local_greet(name: str) -> str:
        return f"Hello, {name}"

    assert local_greet("Ana") == "Hello, Ana"
    assert registry.get("hi") is local_greet


def test_invoke_keyword_arguments(registry: Registry) -> None:
    registry.register(build_command(add))
    assert registry.invoke("add", a=2) == 3
    assert registry.invoke("add", a=2, b=5) == 7


def test_invoke_by_alias(registry: Registry) -> None:
    registry.register(build_command(greet, aliases=("hi",)))
    assert registry.invoke("hi", name="Ana") == "Hello, Ana"


def test_invoke_missing_command(registry: Registry) -> None:
    with pytest.raises(CommandNotFoundError, match="'missing'"):
        registry.invoke("missing", x=1)


def test_invoke_missing_argument_delegates_to_callable(
    registry: Registry,
) -> None:
    registry.register(build_command(add))
    with pytest.raises(TypeError):
        registry.invoke("add")


def test_invoke_unexpected_argument_delegates_to_callable(
    registry: Registry,
) -> None:
    registry.register(build_command(add))
    with pytest.raises(TypeError):
        registry.invoke("add", a=1, unexpected=2)


def test_invoke_propagates_user_exception(registry: Registry) -> None:
    def boom() -> None:
        raise RuntimeError("kaboom")

    registry.register(build_command(boom))
    with pytest.raises(RuntimeError, match="kaboom"):
        registry.invoke("boom")


def test_invoke_async_command(registry: Registry) -> None:
    async def fetch(value: int) -> int:
        return value + 1

    registry.register(build_command(fetch))
    result = registry.invoke("fetch", value=41)
    assert asyncio.iscoroutine(result)
    assert asyncio.run(result) == 42


def test_independent_registries_do_not_contaminate_each_other() -> None:
    first = Registry()
    second = Registry()
    first.register(build_command(greet))
    second.register(build_command(greet, aliases=("hi",)))
    assert len(first) == 1
    assert len(second) == 1
    first.unregister("greet")
    assert "greet" not in first
    assert second.get("greet") is not None
    second.unregister("hi")
    assert "greet" not in second


def test_invoke_does_not_hold_lock(registry: Registry) -> None:
    completed = threading.Event()

    def probe() -> bool:
        def reader() -> None:
            registry.names()
            completed.set()

        thread = threading.Thread(target=reader)
        thread.start()
        thread.join(timeout=5)
        return completed.is_set()

    registry.register(build_command(probe))
    assert registry.invoke("probe") is True


def test_invoked_function_can_register_commands(registry: Registry) -> None:
    def registrar() -> int:
        registry.create_command(add)
        return len(registry)

    registry.register(build_command(registrar))
    assert registry.invoke("registrar") == 2
    assert "add" in registry


def test_concurrent_registration_and_reads(registry: Registry) -> None:
    def make_function(offset: int) -> Callable[[int], int]:
        def computed(value: int) -> int:
            return value + offset

        return computed

    def register_batch(batch: int) -> None:
        for index in range(25):
            registry.create_command(make_function(index), name=f"cmd_{batch}_{index}")

    def read_batch() -> int:
        count = 0
        for _ in range(50):
            count = len(registry.names())
            registry.list()
        return count

    with ThreadPoolExecutor(max_workers=8) as executor:
        register_futures = [
            executor.submit(register_batch, batch) for batch in range(8)
        ]
        read_futures = [executor.submit(read_batch) for _ in range(4)]
        for future in register_futures:
            future.result(timeout=30)
        for future in read_futures:
            future.result(timeout=30)

    assert len(registry) == 200
    assert set(registry.names()) == {
        f"cmd_{batch}_{index}" for batch in range(8) for index in range(25)
    }
    assert registry.invoke("cmd_3_4", value=10) == 14


def test_registry_define_func_with_name_kwarg(registry: Registry) -> None:
    def plain(value: int) -> int:
        return value

    command = registry.define(plain, name="renamed_plain")
    assert command.name == "renamed_plain"
    assert registry.get("renamed_plain") is command
    assert "plain" not in registry


def test_method_decoration_does_not_bind_instance(registry: Registry) -> None:
    # Documented limitation: Command is not a descriptor, so decorating an
    # instance method registers the unbound signature (including self) and
    # instance access does not pass the instance automatically.
    class Service:
        @registry.define(name="meth")
        def meth(self, x: int) -> int:
            return x + 1

    assert Service.meth is registry.get("meth")
    assert [parameter.name for parameter in registry.get("meth").parameters] == [
        "self",
        "x",
    ]
    dynamic = cast(Callable[..., int], Service().meth)
    with pytest.raises(TypeError):
        dynamic(1)


def test_concurrent_alias_conflict_exactly_one_winner() -> None:
    registry = Registry()

    def attempt(index: int) -> str:
        def func(value: int) -> int:
            return value + index

        command = registry.create_command(
            func, name=f"cmd_{index}", aliases=("shared",)
        )
        return command.name

    outcomes: list[str] = []
    conflicts = 0
    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(attempt, index) for index in range(16)]
        for future in futures:
            try:
                outcomes.append(future.result(timeout=30))
            except CommandAlreadyRegisteredError:
                conflicts += 1

    assert len(outcomes) == 1
    assert conflicts == 15
    assert len(registry) == 1
    assert registry.get("shared").name == outcomes[0]
    assert registry.names() == (outcomes[0],)


def test_concurrent_unregister_exactly_one_success() -> None:
    registry = Registry()
    registry.register(build_command(greet, aliases=("hi",)))

    successes = 0
    failures = 0
    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(registry.unregister, "greet") for _ in range(16)]
        for future in futures:
            try:
                future.result(timeout=30)
                successes += 1
            except CommandNotFoundError:
                failures += 1

    assert successes == 1
    assert failures == 15
    assert len(registry) == 0


def test_repeated_register_unregister_cycles(registry: Registry) -> None:
    command = build_command(greet, aliases=("hi",))
    for _ in range(50):
        registry.register(command)
        assert len(registry) == 1
        assert registry.get("hi") is command
        registry.unregister("hi")
        assert len(registry) == 0


def test_concurrent_register_unregister_churn_consistency() -> None:
    registry = Registry()

    def churn(index: int) -> None:
        def func(value: int) -> int:
            return value + index

        command = registry.create_command(func, name=f"churn_{index}")
        for _ in range(20):
            registry.unregister(command.name)
            registry.register(command)

    def read_loop() -> None:
        for _ in range(100):
            current_names = registry.names()
            registry.list()
            for name in current_names:
                assert name.startswith("churn_") or name == "shared"

    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(churn, index) for index in range(8)]
        futures.extend(executor.submit(read_loop) for _ in range(4))
        for future in futures:
            future.result(timeout=60)

    assert len(registry) == 8
    assert set(registry.names()) == {f"churn_{index}" for index in range(8)}


def test_metadata_driven_registration_metadata_preserved(
    registry: Registry,
) -> None:
    metadata = CommandMetadata(name="greet", aliases=("hi",), hidden=True)
    registry.register(Command(greet, metadata))
    assert registry.get("greet").metadata.hidden is True
