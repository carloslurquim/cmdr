# Patterns

`cmdr` is a registry, not a terminal parser or an execution policy engine.
Your application owns parsing, permissions, and confirmation steps.

## Dynamic dispatch

Resolve a command from untrusted input only after validating the name.

```python
from cmdr import Registry, build_command

registry = Registry()
registry.register(build_command(lambda: "ok", name="status"))

requested = "status"
if requested in registry:
    print(registry.invoke(requested))
```

Unknown names never overwrite an existing command. A duplicate registration
is an explicit error.

## Plugin-style modules

Each module can own a `Registry` instance without touching the global one.

```python
from cmdr import Registry

plugins = Registry()

@plugins.define(name="plugins.reload", aliases=("reload",))
def reload_plugins() -> None:
    ...
```

## Grouping and filtering

`group`, `tags`, `hidden`, and `deprecated` are metadata, not behavior. Use
them to build your own listings or admin views.

```python
from cmdr import build_command

visible = build_command(
    lambda: 1,
    name="visible",
    tags=("stable",),
    group="core",
)
hidden = build_command(lambda: 2, name="hidden", hidden=True)

assert [command.name for command in (visible, hidden) if not command.hidden] == ["visible"]
```

## Error boundaries

Let user exceptions propagate. Wrap calls at your own boundary if you need
logging or translation.

```python
from cmdr import CmdrError, get_command

try:
    get_command("missing")
except CmdrError as error:
    print(error)
```
