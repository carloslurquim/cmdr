# Quick start

`cmdr` registers ordinary functions without changing how you call them.

## Global registry

`@define` registers a command globally and returns a `Command` that still
behaves like the original function.

```python
from cmdr import define, get_command, unregister_command

@define(aliases=("hello",), tags=("demo",))
def greet(name: str) -> str:
    return f"Hello, {name}!"

assert greet("Ada") == "Hello, Ada!"
assert get_command("hello")("Ada") == "Hello, Ada!"

unregister_command("hello")
```

`@command` is an alias for `@define`.

## Private registry

Use `Registry` when commands must not be visible globally.

```python
from cmdr import Registry

registry = Registry()

@registry.define(name="sum", aliases=("add",))
def add(a: int, b: int = 1) -> int:
    return a + b

assert registry.invoke("add", a=4) == 5
assert registry.names() == ("sum",)
assert registry.get("add") is registry.get("sum")
```

## Build without registering

`build_command` creates an introspectable command without adding it to a
registry. Register it later with `registry.register(command)`.

```python
from cmdr import build_command

def scale(value: int, factor: int = 2) -> int:
    return value * factor

command = build_command(scale, description="Multiply a value")
assert command(3) == 6
assert command.parameters[0].name == "value"
```

## Async commands

Async functions keep their coroutine contract. Awaiting is your job.

```python
import asyncio

from cmdr import Registry

registry = Registry()

@registry.define
async def fetch(value: int) -> int:
    return value + 1

assert asyncio.run(registry.invoke("fetch", value=41)) == 42
```

## Validation

Names and aliases start with a letter or underscore and contain only letters,
digits, underscores, and hyphens. A duplicate name or alias is an error;
`cmdr` never overwrites an existing command.
