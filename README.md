# cmdr

Small, typed command registry for Python functions. Decorate once, call
normally, resolve by name or alias when needed.

| Item | Value |
| --- | --- |
| Python | 3.12+ |
| Distribution | `cmdr-registry` |
| Runtime dependencies | None |
| State | Thread-safe, deterministic |
| Release | 1.1.2 |

## Install

```bash
pip install cmdr-registry
```

The distribution installs the `cmdr` module; imports stay unchanged.

## Use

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

`@command` is an alias for `@define`. Async commands return their coroutine;
`cmdr` never manages event loops.

| API | Role |
| --- | --- |
| `define`, `command` | Register in the global registry. |
| `Registry`, `get_global_registry` | Own isolated registries. |
| `build_command` | Build without registering. |
| `Command`, `CommandMetadata`, `ParameterInfo` | Callable and metadata records. |
| `get_command`, `unregister_command` | Global lookup helpers. |
| `CmdrError` hierarchy | Public errors. |

Names match `^[A-Za-z_][A-Za-z0-9_-]*$`; duplicates never overwrite. User
exceptions propagate unchanged.

## Experimental integrations

Opt-in, dependency-free helpers in `cmdr.experimental`. Their API may change.

| Helper | Role |
| --- | --- |
| `render_registry` | Aligned terminal listing, optional ANSI colors. |
| `command_catalog` | JSON-friendly catalog for API or backend layers. |
| `LoggedRegistry` | Logs successful and failed invocations. |

```python
from cmdr.experimental import command_catalog, render_registry

print(render_registry(registry, color=True))
print(command_catalog(registry))
```

## Examples

```bash
PYTHONPATH=src python3 examples/01_define_and_lookup.py
```

Directory: [examples](examples/README.md).

## Develop

```bash
uv sync --group dev
uv run ruff check --fix src tests examples
uv run ruff format src tests examples
uv run pytest --cov --cov-report=term-missing
```

## Docs

Guides and API reference: [carloslurquim.github.io/cmdr](https://carloslurquim.github.io/cmdr/).

Add an `.mdx` file under `docs/` with `title`, `description`, and `order`
frontmatter. The site, navigation, search index, and GitHub Pages deployment
are generated automatically.

```bash
uv run python tools/build_docs.py
```

## License

MIT. See [LICENSE](LICENSE).
