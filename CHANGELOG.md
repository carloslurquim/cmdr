# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.3] - 2026-12-27

### Changed

- Documentation site now uses a Docusaurus/Fumadocs-style shell: top bar,
  grouped sidebar with icons, content cards, breadcrumbs, pager, and TOC.
- MDX links and anchors are validated during generation; empty states and
  focus styles are explicit.

### Fixed

- Inner documentation pages keep the content card, so tables and code blocks
  render correctly at every viewport size.
- Mobile navigation stays on one horizontal strip instead of wrapping into
  section labels.

## [1.1.2] - 2026-12-27

### Added

- Generated, framework-free documentation site in `site/` from MDX files in
  `docs/`, with automatic navigation, filtering, TOC, and GitHub Pages workflow.
- `tools/build_docs.py` validates links and builds deterministic output.

### Changed

- Registry resolution now uses one dictionary lookup for names and aliases.
- README focuses on usage and links to the generated documentation.

## [1.1.1] - 2026-12-27

### Added

- `scripts/publish_pypi.py` builds, validates, and uploads both distributions
  with a single `PYPI_TOKEN`; the "Publish to PyPI" workflow uses it.
- Distribution URL and PyPI install instructions.

### Changed

- The distribution is named `cmdr-registry` because `cmdr` is already taken
  on PyPI. The import module remains `cmdr`, so user code does not change.

## [1.1.0] - 2026-12-27

### Added

- `cmdr` is the new package name, replacing `cmdc`; `CmdrError` replaces
  `CmdcError` as the base exception.
- `build_command()` is now exported from the package root, so
  `from cmdr import build_command` works without importing `cmdr.command`.
- Four runnable examples under `examples/`, with a short index.
- Experimental integrations: `render_registry`, `command_catalog`, and
  `LoggedRegistry` under `cmdr.experimental`.
- GitHub Actions CI and release workflows, Dependabot updates, and repository
  metadata (`.gitignore`, `.gitattributes`, project URLs).

### Changed

- Command creation now inspects the callable signature once instead of twice;
  `Command.return_annotation` is cached at creation time.
- Tag validation deduplicates with a set while preserving order.
- README rewritten as a shorter guide. Lint and format checks now include
  `examples/`.
- Tests reorganized into domain-based `spec.py` folders with shared fixtures.
- Ruff now enforces docstrings, annotations, and pytest conventions.
- PEP 639 license metadata: `license = "MIT"` (SPDX expression) with
  `license-files = ["LICENSE"]`; the `uv_build` build requirement is
  bounded (`>=0.10.0,<0.15.0`) for reproducible sdist builds.

### Fixed

- Signature inspection failures at command creation (for example some
  builtin types or a malformed `__signature__`) now raise
  `CommandValidationError` chained from the original error instead of
  leaking a raw `ValueError`.
- `LICENSE` is now declared via `license-files` and shipped in both the
  wheel (`dist-info/licenses/`) and the sdist; tests are included in the
  sdist via `source-include`.
- A `py.typed` marker is now shipped so downstream type checkers treat
  the installed package as typed (PEP 561).
- CI pins the matrix interpreter through `uv python install` and
  `uv sync --python` so each matrix job runs on its declared version.
- Mutating frozen metadata on Python 3.12 now raises
  `FrozenInstanceError` uniformly instead of the standard library's
  cryptic `TypeError` for unknown attributes (3.12 dataclasses defect,
  fixed upstream in 3.13).
- Strict type checking now passes: `parameters_from_signature` is a public
  introspection helper, and terminal flag rows are explicitly typed.

## [1.0.0] - 2026-12-27

### Added

- `Command[P, R]` wrapper that preserves the wrapped callable's signature,
  delegates calls unchanged, and exposes immutable metadata.
- `@define` decorator (with `@command` alias) supporting bare and
  parameterized usage, registering commands in a global registry.
- `Registry` with `register()`, `unregister()`, `get()`,
  `create_command()`, `define()`, `names()`, `list()`, `invoke()`, and
  `clear()`, including deterministic alias resolution and thread-safe
  state guarded by `threading.RLock`.
- Frozen, slotted `CommandMetadata` with validation of names, aliases,
  tags, group, and flags at creation time.
- Signature and parameter introspection via `Command.signature`,
  `Command.parameters`, `Command.return_annotation`, and the
  `ParameterInfo` type.
- Public exception hierarchy: `CmdrError`, `CommandNotFoundError`,
  `CommandAlreadyRegisteredError`, `InvalidMetadataError`, and
  `CommandValidationError`.
- Support for synchronous and asynchronous functions without managing
  event loops.
