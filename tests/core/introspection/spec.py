"""Tests for signature and parameter introspection."""

from __future__ import annotations

import inspect
from dataclasses import FrozenInstanceError

import pytest

from cmdr import ParameterInfo
from cmdr.introspection import parameters_of, return_annotation_of, signature_of


def sample(
    a: int, /, b: str = "x", *args: float, c: bool = True, **kwargs: object
) -> str:
    return b


def _unannotated_impl(a: object, b: object = 2) -> object:
    return a


# Simulate a function defined without annotations: inspect then reports
# ``Parameter.empty`` for every annotation.
_unannotated_impl.__annotations__ = {}
unannotated = _unannotated_impl


def no_parameters() -> None:
    return None


def test_signature_of() -> None:
    assert signature_of(sample) == inspect.signature(sample)


def test_parameters_of_kinds_and_required() -> None:
    parameters = parameters_of(sample)
    assert [parameter.name for parameter in parameters] == [
        "a",
        "b",
        "args",
        "c",
        "kwargs",
    ]
    assert [parameter.kind for parameter in parameters] == [
        inspect.Parameter.POSITIONAL_ONLY,
        inspect.Parameter.POSITIONAL_OR_KEYWORD,
        inspect.Parameter.VAR_POSITIONAL,
        inspect.Parameter.KEYWORD_ONLY,
        inspect.Parameter.VAR_KEYWORD,
    ]
    assert [parameter.required for parameter in parameters] == [
        True,
        False,
        False,
        False,
        False,
    ]


def test_parameters_of_annotations_and_defaults() -> None:
    # Annotations are strings because this module uses future annotations;
    # inspect returns them unevaluated.
    parameters = parameters_of(sample)
    assert parameters[0].annotation == "int"
    assert parameters[0].default is inspect.Parameter.empty
    assert parameters[0].has_default is False
    assert parameters[1].annotation == "str"
    assert parameters[1].default == "x"
    assert parameters[1].has_default is True
    assert parameters[2].annotation == "float"
    assert parameters[3].annotation == "bool"
    assert parameters[3].default is True
    assert parameters[4].annotation == "object"


def test_keyword_only_required_parameter() -> None:
    def target(*, needed: int, optional: str = "y") -> None:
        return None

    parameters = parameters_of(target)
    assert parameters[0].required is True
    assert parameters[1].required is False


def test_unannotated_function() -> None:
    parameters = parameters_of(unannotated)
    assert parameters[0].annotation is inspect.Parameter.empty
    assert parameters[0].required is True
    assert parameters[1].annotation is inspect.Parameter.empty
    assert parameters[1].default == 2
    assert return_annotation_of(unannotated) is inspect.Parameter.empty


def test_return_annotation_of() -> None:
    assert return_annotation_of(sample) == "str"
    assert return_annotation_of(no_parameters) == "None"


def test_no_parameters() -> None:
    assert parameters_of(no_parameters) == ()
    assert signature_of(no_parameters).parameters == {}


def test_parameter_info_is_frozen_and_slotted() -> None:
    info = parameters_of(sample)[0]
    assert isinstance(info, ParameterInfo)
    attribute = "name"
    with pytest.raises(FrozenInstanceError):
        setattr(info, attribute, "other")
    assert not hasattr(info, "__dict__")
    new_attribute = "new_attribute"
    with pytest.raises(AttributeError):
        setattr(info, new_attribute, 1)
    with pytest.raises(FrozenInstanceError):
        delattr(info, "name")
    with pytest.raises(FrozenInstanceError):
        delattr(info, new_attribute)
