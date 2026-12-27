"""Tests for CommandMetadata validation and immutability."""

from __future__ import annotations

import pickle
from dataclasses import FrozenInstanceError, fields
from typing import cast

import pytest

from cmdr import CommandMetadata, InvalidMetadataError


def make_metadata(
    name: object = "cmd",
    description: object = "",
    aliases: object = (),
    tags: object = (),
    group: object = None,
    hidden: object = False,
    deprecated: object = False,
) -> CommandMetadata:
    """Construct metadata from untyped values to exercise runtime validation."""
    return CommandMetadata(
        name=cast(str, name),
        description=cast(str, description),
        aliases=cast(tuple[str, ...], aliases),
        tags=cast(tuple[str, ...], tags),
        group=cast(str | None, group),
        hidden=cast(bool, hidden),
        deprecated=cast(bool, deprecated),
    )


def test_defaults() -> None:
    metadata = CommandMetadata(name="cmd")
    assert metadata.description == ""
    assert metadata.aliases == ()
    assert metadata.tags == ()
    assert metadata.group is None
    assert metadata.hidden is False
    assert metadata.deprecated is False
    assert metadata.all_names == ("cmd",)


def test_field_set_is_exactly_v1_surface() -> None:
    assert [field.name for field in fields(CommandMetadata)] == [
        "name",
        "description",
        "aliases",
        "tags",
        "group",
        "hidden",
        "deprecated",
    ]


def test_values_stored() -> None:
    metadata = make_metadata(
        name="greet",
        description="Say hi",
        aliases=("hi", "hello"),
        tags=("demo", "v1"),
        group="examples",
        hidden=True,
        deprecated=True,
    )
    assert metadata.name == "greet"
    assert metadata.description == "Say hi"
    assert metadata.aliases == ("hi", "hello")
    assert metadata.tags == ("demo", "v1")
    assert metadata.group == "examples"
    assert metadata.hidden is True
    assert metadata.deprecated is True
    assert metadata.all_names == ("greet", "hi", "hello")


def test_metadata_is_frozen() -> None:
    metadata = make_metadata()
    attribute = "name"
    with pytest.raises(FrozenInstanceError):
        setattr(metadata, attribute, "other")


def test_metadata_has_no_dict() -> None:
    metadata = make_metadata()
    assert not hasattr(metadata, "__dict__")
    attribute = "new_attribute"
    with pytest.raises(AttributeError):
        setattr(metadata, attribute, 1)


def test_metadata_deletion_blocked() -> None:
    metadata = make_metadata()
    with pytest.raises(FrozenInstanceError):
        delattr(metadata, "name")
    with pytest.raises(FrozenInstanceError):
        delattr(metadata, "new_attribute")


def test_metadata_pickle_roundtrip() -> None:
    metadata = make_metadata(name="cmd", aliases=("c",), tags=("t",), group="g")
    restored = pickle.loads(pickle.dumps(metadata))
    assert restored == metadata
    assert hash(restored) == hash(metadata)


@pytest.mark.parametrize(
    "name", ["a", "A", "_x", "a-b", "a1", "a_b-c9", "ABC", "_", "a--b"]
)
def test_valid_names(name: str) -> None:
    assert make_metadata(name=name).name == name


@pytest.mark.parametrize(
    "name",
    ["", " ", " x", "x ", "a b", "a.b", "a/b", "-a", "1a", "é", "a!", "a:b", "a_b c"],
)
def test_invalid_names(name: str) -> None:
    with pytest.raises(InvalidMetadataError):
        make_metadata(name=name)


@pytest.mark.parametrize("name", [123, None, b"cmd", 1.5, ["cmd"]])
def test_non_string_names(name: object) -> None:
    with pytest.raises(InvalidMetadataError, match="must be a string"):
        make_metadata(name=name)


def test_duplicate_aliases_rejected() -> None:
    with pytest.raises(InvalidMetadataError, match="Duplicate command aliases"):
        make_metadata(aliases=("hi", "hi"))


def test_alias_equal_to_name_rejected() -> None:
    with pytest.raises(InvalidMetadataError, match="duplicates the command name"):
        make_metadata(name="greet", aliases=("hi", "greet"))


@pytest.mark.parametrize("aliases", [("a b",), ("-bad",), ("",), (123,), (None,)])
def test_invalid_alias_values(aliases: tuple[object, ...]) -> None:
    with pytest.raises(InvalidMetadataError):
        make_metadata(aliases=aliases)


def test_aliases_single_string_rejected() -> None:
    with pytest.raises(InvalidMetadataError, match="not a single string"):
        make_metadata(aliases="hi")


def test_aliases_non_iterable_rejected() -> None:
    with pytest.raises(InvalidMetadataError, match="must be an iterable"):
        make_metadata(aliases=123)


def test_aliases_list_converted_to_tuple() -> None:
    metadata = make_metadata(aliases=["hi", "hello"])
    assert metadata.aliases == ("hi", "hello")
    assert isinstance(metadata.aliases, tuple)


def test_tags_deduplicated_preserving_order() -> None:
    metadata = make_metadata(tags=("b", "a", "b", "c", "a"))
    assert metadata.tags == ("b", "a", "c")


def test_valid_tags() -> None:
    metadata = make_metadata(tags=("v1.0", "a-b", "1st", "_x"))
    assert metadata.tags == ("v1.0", "a-b", "1st", "_x")


@pytest.mark.parametrize("tags", [("",), ("a b",), ("a/b",), (123,), (None,)])
def test_invalid_tags(tags: tuple[object, ...]) -> None:
    with pytest.raises(InvalidMetadataError):
        make_metadata(tags=tags)


def test_tags_single_string_rejected() -> None:
    with pytest.raises(InvalidMetadataError, match="not a single string"):
        make_metadata(tags="demo")


def test_tags_non_iterable_rejected() -> None:
    with pytest.raises(InvalidMetadataError, match="must be an iterable"):
        make_metadata(tags=123)


def test_group_values() -> None:
    assert make_metadata(group=None).group is None
    assert make_metadata(group="examples").group == "examples"
    assert make_metadata(group="data.tools").group == "data.tools"


@pytest.mark.parametrize("group", ["", "a b", "-bad", 123, b"group"])
def test_invalid_groups(group: object) -> None:
    with pytest.raises(InvalidMetadataError, match="Invalid command group"):
        make_metadata(group=group)


@pytest.mark.parametrize("description", [123, None, b"text", ["text"]])
def test_invalid_description(description: object) -> None:
    with pytest.raises(InvalidMetadataError, match="description must be a string"):
        make_metadata(description=description)


@pytest.mark.parametrize("hidden", [1, 0, "yes", None])
def test_invalid_hidden(hidden: object) -> None:
    with pytest.raises(InvalidMetadataError, match="hidden flag must be a bool"):
        make_metadata(hidden=hidden)


@pytest.mark.parametrize("deprecated", [1, 0, "yes", None])
def test_invalid_deprecated(deprecated: object) -> None:
    with pytest.raises(InvalidMetadataError, match="deprecated flag must be a bool"):
        make_metadata(deprecated=deprecated)


def test_equality_and_hash() -> None:
    first = make_metadata(name="cmd", aliases=("c",))
    second = make_metadata(name="cmd", aliases=("c",))
    assert first == second
    assert hash(first) == hash(second)
    assert first != make_metadata(name="other")
