"""Checks for terminal rendering."""

from __future__ import annotations

from cmdr.experimental.terminal import render_registry
from tests.support import sample_registry


def check_aligned_listing() -> None:
    output = render_registry(sample_registry())
    lines = output.splitlines()
    assert len(lines) == 2
    assert lines[0].startswith("greet / hi")
    assert lines[0].index("Greet someone") == lines[1].index("Add numbers")


def check_hidden_and_color() -> None:
    registry = sample_registry()
    assert "helper" not in render_registry(registry)
    assert "helper" in render_registry(registry, include_hidden=True)
    assert "\033[36m" in render_registry(registry, color=True)


def check_empty_registry() -> None:
    from cmdr import Registry

    assert render_registry(Registry()) == "No commands registered."
