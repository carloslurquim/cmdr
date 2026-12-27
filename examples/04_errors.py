from cmdr import (
    CommandAlreadyRegisteredError,
    CommandNotFoundError,
    InvalidMetadataError,
    Registry,
    build_command,
)

registry = Registry()


@registry.define(aliases=("sum",))
def add(a: int, b: int) -> int:
    return a + b


try:
    registry.create_command(lambda: 0, name="add")
except CommandAlreadyRegisteredError as error:
    print("duplicate:", error)

try:
    registry.get("missing")
except CommandNotFoundError as error:
    print("missing:", error)

try:
    build_command(lambda: 0, name="not a name")
except InvalidMetadataError as error:
    print("invalid metadata:", error)

print("registered:", registry.names())
