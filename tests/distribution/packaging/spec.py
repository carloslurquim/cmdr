"""Packaging metadata guards for the built distributions."""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import cast

from cmdr import __version__

ROOT = Path(__file__).resolve().parents[3]


def load_project() -> dict[str, object]:
    with (ROOT / "pyproject.toml").open("rb") as stream:
        data = tomllib.load(stream)
    project = data["project"]
    assert isinstance(project, dict)
    return cast(dict[str, object], project)


def test_runtime_dependencies_are_zero() -> None:
    assert load_project()["dependencies"] == []


def test_requires_python_floor() -> None:
    assert load_project()["requires-python"] == ">=3.12"


def test_version_matches_package() -> None:
    assert load_project()["version"] == __version__


def test_py_typed_marker_present() -> None:
    # PEP 561: without this marker, downstream type checkers treat the
    # installed package as untyped.
    assert (ROOT / "src" / "cmdr" / "py.typed").is_file()


def test_license_file_is_declared_and_present() -> None:
    # uv_build only ships files referenced by license-files; without this
    # declaration LICENSE would be missing from wheel and sdist.
    assert load_project()["license"] == "MIT"
    assert load_project()["license-files"] == ["LICENSE"]
    license_path = ROOT / "LICENSE"
    assert license_path.is_file()
    assert license_path.read_text(encoding="utf-8").strip() != ""
