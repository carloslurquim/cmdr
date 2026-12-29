# Experimental integrations

Helpers in `cmdr.experimental` are dependency-free and opt-in. Their API may
change between releases; keep core code independent of them.

| Helper | Role |
| --- | --- |
| `render_registry` | Aligned terminal listing, optional ANSI colors. |
| `command_catalog` | JSON-friendly catalog for API or backend layers. |
| `LoggedRegistry` | Logs successful and failed invocations. |

## Terminal listing

```python
from cmdr.experimental import render_registry

print(render_registry(registry, color=True))
```

## Backend catalog

```python
from cmdr.experimental import command_catalog

catalog = command_catalog(registry)
```

Defaults are omitted from the catalog because they may not be
JSON-serializable.

## Logging

```python
import logging

from cmdr.experimental import LoggedRegistry

registry = LoggedRegistry(logging.getLogger("commands"))
```

`LoggedRegistry` inherits every `Registry` method and logs both successes and
failures through the standard library `logging` module.
