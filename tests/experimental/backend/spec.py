"""Checks for the backend catalog."""

from __future__ import annotations

import json

from cmdr.experimental.backend import command_catalog
from tests.support import sample_registry


def check_catalog_is_json_ready() -> None:
    catalog = command_catalog(sample_registry())
    json.dumps(catalog)
    assert [entry["name"] for entry in catalog] == ["greet", "add"]
    assert catalog[0]["aliases"] == ["hi"]
    assert catalog[1]["parameters"][0]["annotation"] == "int"


def check_hidden_filter() -> None:
    registry = sample_registry()
    assert len(command_catalog(registry)) == 2
    assert len(command_catalog(registry, include_hidden=True)) == 3
