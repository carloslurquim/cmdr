# Performance

`cmdr` keeps the hot path small: a command call is one direct function call,
and a registry lookup is one dictionary read under a re-entrant lock.

| Operation | Cost |
| --- | --- |
| `command(...)` | Direct delegation to the wrapped callable. |
| `registry.get(name)` | One resolved-name lookup. |
| `registry.invoke(name, **kwargs)` | Lookup plus keyword call. |
| `names()`, `list()` | Immutable snapshots under the lock. |

## Build-time work

Signature inspection, metadata validation, and alias normalization happen
when a command is built, not on every call. The return annotation is cached
on the command.

## Threading

Shared registry state is guarded by an `RLock`. Snapshots are taken under the
lock, and user functions are never invoked while it is held.

```python
from cmdr import Registry

registry = Registry()
snapshot = registry.list()
```

## Practical advice

- Build commands at import time or startup, not in the request hot path.
- Keep aliases short: every alias is another resolved name.
- Use direct calls when dynamic dispatch is not needed.
