"""Backend-facing command catalog."""

from __future__ import annotations

import inspect
from typing import Any

from cmdr.introspection import ParameterInfo
from cmdr.registry import Registry

__all__ = ["command_catalog"]


def _annotation_name(annotation: object) -> str | None:
    """Return a stable label for an annotation."""
    if annotation is inspect.Parameter.empty:
        return None
    if isinstance(annotation, str):
        return annotation
    name: object = getattr(annotation, "__name__", None)
    return name if isinstance(name, str) else str(annotation)


def _parameter_record(parameter: ParameterInfo) -> dict[str, Any]:
    """Return one JSON-friendly parameter record."""
    return {
        "name": parameter.name,
        "required": parameter.required,
        "has_default": parameter.has_default,
        "annotation": _annotation_name(parameter.annotation),
    }


def command_catalog(
    registry: Registry, *, include_hidden: bool = False
) -> list[dict[str, Any]]:
    """Return a JSON-friendly catalog of registered commands.

    Defaults are omitted because they may not be JSON-serializable.
    """
    return [
        {
            "name": command.name,
            "description": command.description,
            "aliases": list(command.aliases),
            "tags": list(command.tags),
            "group": command.group,
            "hidden": command.hidden,
            "deprecated": command.deprecated,
            "parameters": [
                _parameter_record(parameter) for parameter in command.parameters
            ],
        }
        for command in registry.list()
        if include_hidden or not command.hidden
    ]
