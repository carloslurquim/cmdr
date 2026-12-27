"""Signature and parameter introspection helpers.

These helpers operate on plain callables and depend on no other cmdr
module, so ``command`` can build on them without an import cycle.
"""

from __future__ import annotations

import inspect
from collections.abc import Callable
from dataclasses import FrozenInstanceError, dataclass
from enum import Enum

from cmdr.types import P, R

__all__ = [
    "ParameterInfo",
    "parameters_from_signature",
    "parameters_of",
    "return_annotation_of",
    "signature_of",
]


@dataclass(frozen=True, slots=True)
class ParameterInfo:
    """Static information about a single callable parameter.

    ``annotation`` is ``inspect.Parameter.empty`` when the parameter has no
    annotation. ``default`` is ``inspect.Parameter.empty`` when the
    parameter has no default value. ``kind`` is the
    ``inspect.Parameter`` kind enum member (typed as ``Enum`` because
    typeshed does not expose the kind enum class publicly).
    """

    name: str
    annotation: object
    default: object
    kind: Enum
    required: bool

    @property
    def has_default(self) -> bool:
        """Whether the parameter declares a default value."""
        return self.default is not inspect.Parameter.empty


# Compatibility shim for the Python 3.12 frozen slotted dataclass
# __setattr__/__delattr__ defect; see cmdr.metadata for details.
def _blocked_setattr(self: ParameterInfo, name: str, value: object) -> None:
    raise FrozenInstanceError(f"cannot assign to field {name!r}")


def _blocked_delattr(self: ParameterInfo, name: str) -> None:
    raise FrozenInstanceError(f"cannot delete field {name!r}")


ParameterInfo.__setattr__ = _blocked_setattr
ParameterInfo.__delattr__ = _blocked_delattr


def signature_of(func: Callable[P, R]) -> inspect.Signature:
    """Return ``inspect.signature(func)`` for a callable."""
    return inspect.signature(func)


def parameters_of(func: Callable[P, R]) -> tuple[ParameterInfo, ...]:
    """Return ``ParameterInfo`` entries for a callable, in order.

    A parameter is required when it has no default and is not a
    ``*args`` or ``**kwargs`` parameter.
    """
    return parameters_from_signature(inspect.signature(func))


def parameters_from_signature(
    signature: inspect.Signature,
) -> tuple[ParameterInfo, ...]:
    """Build parameter records from an already inspected signature."""
    parameters: list[ParameterInfo] = []
    for parameter in signature.parameters.values():
        required = (
            parameter.default is inspect.Parameter.empty
            and parameter.kind
            not in (
                inspect.Parameter.VAR_POSITIONAL,
                inspect.Parameter.VAR_KEYWORD,
            )
        )
        parameters.append(
            ParameterInfo(
                name=parameter.name,
                annotation=parameter.annotation,
                default=parameter.default,
                kind=parameter.kind,
                required=required,
            )
        )
    return tuple(parameters)


def return_annotation_of(func: Callable[P, R]) -> object:
    """Return the return annotation, or ``inspect.Parameter.empty``."""
    return inspect.signature(func).return_annotation
