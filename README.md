<p align="left">
  <!--<img alt="cmdr" src="./assets/cmdr-banner.svg" width="100%">-->
  <h1>cmdr</h1>
</p>

![CI](https://github.com/carloslurquim/cmdr/workflows/CI/badge.svg)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue)

Use this package to easily define and resolve typed Python commands.

## Examples

```python
from cmdr import define, get_command

@define(description="Greet someone", aliases=("hi",))
def greet(name: str) -> str:
    return f"Hello, {name}!"

greet("Ana")             # "Hello, Ana!"
get_command("hi")("Bo")  # "Hello, Bo!"
```

### Isolated Registries

```python
from cmdr import Registry

registry = Registry()

@registry.define(aliases=("sum",))
def add(a: int, b: int = 1) -> int:
    return a + b

registry.invoke("sum", a=4, b=6)  # 10
```

### Async Commands

```python
@define
async def fetch(url: str) -> str:
    ...

fetch("https://example.com")  # returns a coroutine
```

`cmdr` never manages event loops. Async commands return their coroutine and
that is it.

### Build Without Registering

```python
from cmdr import build_command

cmd = build_command(lambda x: x * 2, name="double")
cmd(21)  # 42
```

### Inspect Metadata

```python
command = get_command("greet")

command.name         # "greet"
command.description  # "Greet someone"
command.aliases      # ("hi",)
```

### Unregister

```python
from cmdr import unregister_command

unregister_command("greet")
```

## Names

Names match `^[A-Za-z_][A-Za-z0-9_-]*$`. Duplicates never overwrite. User
exceptions propagate unchanged.

## API

| Item | Role |
| --- | --- |
| `define`, `command` | Register in the global registry. |
| `Registry`, `get_global_registry` | Own isolated registries. |
| `build_command` | Build without registering. |
| `Command`, `CommandMetadata`, `ParameterInfo` | Callable and metadata records. |
| `get_command`, `unregister_command` | Global lookup helpers. |
| `CmdrError` hierarchy | Public errors. |

`@command` is an alias for `@define`.

## Installation

You can install this package using pip or uv.

```bash
pip install cmdr-registry
uv add cmdr-registry
```

The distribution installs the `cmdr` module. Imports stay unchanged.

## Features

- Works with sync and async functions
- Global registry by default, isolated `Registry` when you need one
- Aliases, descriptions, and typed parameters in metadata
- Thread-safe and deterministic
- No runtime dependencies
- Names are validated, duplicates never overwrite

## Metadata and typing

`CommandMetadata` and `ParameterInfo` describe what was registered. You can
read them without calling the function.

```python
from cmdr import get_command

command = get_command("add")

command.metadata.parameters  # parameter records
command.metadata.aliases     # ("sum",)
```

`build_command` accepts the same metadata fields as `define`, so you can
create commands outside any registry.

## Advanced Usage

### Global lookup helpers

```python
from cmdr import get_command, unregister_command

get_command("greet")        # Command or None
unregister_command("greet") # removes from the global registry
```

### Isolated registries

```python
from cmdr import get_global_registry

global_registry = get_global_registry()
```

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

More in [examples](examples/README.md).

## Docs

Guides and API reference: [carloslurquim.github.io/cmdr](https://carloslurquim.github.io/cmdr/).

The site uses MkDocs Material. Pages are plain Markdown under `docs/` and the
navigation lives in `mkdocs.yml`. GitHub Pages deploys the strict build from
`.github/workflows/docs.yml`.

```bash
uv sync --group dev
uv run mkdocs serve
uv run mkdocs build --strict --site-dir site
```

## Develop

```bash
uv sync --group dev
uv run ruff check --fix src tests examples
uv run ruff format src tests examples
uv run pytest --cov --cov-report=term-missing
```

## License

MIT. See [LICENSE](LICENSE).

[^1]: Python 3.12 or newer is required.
