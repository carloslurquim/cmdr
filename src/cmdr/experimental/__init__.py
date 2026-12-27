"""Experimental integrations for cmdr.

These helpers are opt-in, dependency-free, and may change between releases.
"""

from cmdr.experimental.backend import command_catalog
from cmdr.experimental.logging import LoggedRegistry
from cmdr.experimental.terminal import render_registry

__all__ = ["LoggedRegistry", "command_catalog", "render_registry"]
