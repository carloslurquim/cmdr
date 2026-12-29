# API reference

Everything below is exported from `cmdr`.

| API | Role |
| --- | --- |
| `define`, `command` | Register in the global registry. |
| `Registry`, `get_global_registry` | Own isolated registries. |
| `build_command` | Build without registering. |
| `Command`, `CommandMetadata`, `ParameterInfo` | Callable and metadata records. |
| `get_command`, `unregister_command` | Global lookup helpers. |
| `CmdrError` hierarchy | Public errors. |

## `@define`

`@define` and `@command` support bare and parameterized use.

```python
from cmdr import define

@define
def ping() -> str:
    return "pong"

@define(description="Greet", aliases=("hi",), tags=("demo",))
def greet(name: str) -> str:
    return f"Hello, {name}!"
```

Metadata: `name`, `description`, `aliases`, `tags`, `group`, `hidden`, and
`deprecated`.

## `Registry`

`Registry` resolves primary names and aliases. Names are case-sensitive.

| Method | Role |
| --- | --- |
| `register(command)` | Register a built command. |
| `create_command(func, **metadata)` | Build and register in one step. |
| `define` | Decorator binding for this registry. |
| `get(name)` | Resolve by primary name or alias. |
| `invoke(name, **kwargs)` | Resolve and call with keyword arguments. |
| `unregister(name)` | Remove a command and its aliases. |
| `names()`, `list()` | Immutable snapshots in registration order. |
| `clear()` | Remove every command. |

`invoke` delegates argument validation to the original callable, so a missing
or unexpected keyword raises `TypeError`. Exceptions from your function
propagate unchanged. For an async function, `invoke` returns its coroutine.

## `Command`

A `Command` is callable and preserves the wrapped function's signature,
`__name__`, `__module__`, `__doc__`, and `__wrapped__`.

| Attribute | Role |
| --- | --- |
| `func` | The original callable. |
| `metadata` | Immutable `CommandMetadata`. |
| `signature` | Inspected `inspect.Signature`. |
| `parameters` | Tuple of `ParameterInfo`. |
| `return_annotation` | Cached return annotation. |

## `CommandMetadata`

Names match `^[A-Za-z_][A-Za-z0-9_-]*$`. Tags and groups also allow dots and
a leading digit. Tags are deduplicated in order. Frozen metadata cannot be
changed after creation.

## Errors

| Error | Raised when |
| --- | --- |
| `CmdrError` | Base class for all public errors. |
| `CommandNotFoundError` | Lookup or unregister misses. |
| `CommandAlreadyRegisteredError` | A name or alias is taken. |
| `InvalidMetadataError` | Metadata fails validation. |
| `CommandValidationError` | A callable signature cannot be inspected. |
