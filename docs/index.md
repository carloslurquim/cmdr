# cmdr

A small, typed command registry for Python functions. Decorate a function
once, call it normally, and resolve it later by name or alias when your
application needs dynamic dispatch.

| | |
| --- | --- |
| Distribution | `cmdr-registry` |
| Import | `cmdr` |
| Python | 3.12+ |
| Runtime dependencies | None |
| License | MIT |

```bash
pip install cmdr-registry
```

```python
from cmdr import Registry, define, get_command

@define(description="Greet someone", aliases=("hi",))
def greet(name: str) -> str:
    return f"Hello, {name}!"

greet("Ana")
get_command("hi")("Bo")

registry = Registry()

@registry.define(aliases=("sum",))
def add(a: int, b: int = 1) -> int:
    return a + b

registry.invoke("sum", a=4, b=6)
```

The distribution is named `cmdr-registry`; the import stays `cmdr`.

## Why cmdr

- No runtime dependencies and a `py.typed` marker.
- Deterministic registries: names, aliases, and snapshots keep registration order.
- Thread-safe lookups: user functions never run while the registry lock is held.
- Async commands stay async; `cmdr` never manages event loops.
- Optional integrations live under `cmdr.experimental`.

## Start here

- [Quick start](quickstart.md) — register, resolve, and invoke commands.
- [API reference](api.md) — the complete public surface.
- [Patterns](patterns.md) — practical application structures.
- [Experimental](experimental.md) — optional helpers.
- [Performance](performance.md) — what stays fast and predictable.
