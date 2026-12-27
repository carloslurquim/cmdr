"""Build, validate, and publish cmdr-registry to PyPI."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def artifacts() -> list[Path]:
    """Return the built source distribution and wheel."""
    dist = ROOT / "dist"
    return sorted(
        (*dist.glob("cmdr_registry-*.tar.gz"), *dist.glob("cmdr_registry-*.whl"))
    )


def twine_env(token: str) -> dict[str, str]:
    """Return the environment twine uses for token authentication."""
    return {**os.environ, "TWINE_USERNAME": "__token__", "TWINE_PASSWORD": token}


def run(*command: str, env: dict[str, str] | None = None) -> None:
    """Run a command from the repository root."""
    subprocess.run(command, cwd=ROOT, check=True, env=env)


def main() -> int:
    """Build, check, and upload the distributions."""
    token = os.environ.get("PYPI_TOKEN", "").strip()
    if not token:
        print("Set PYPI_TOKEN to a PyPI API token.", file=sys.stderr)
        return 1

    run("uv", "build", "--clear")
    files = artifacts()
    if len(files) != 2:
        print(f"Expected two distributions, found {len(files)}.", file=sys.stderr)
        return 1

    paths = [str(path.relative_to(ROOT)) for path in files]
    run("uv", "run", "--frozen", "twine", "check", *paths)
    run(
        "uv",
        "run",
        "--frozen",
        "twine",
        "upload",
        "--non-interactive",
        *paths,
        env=twine_env(token),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
