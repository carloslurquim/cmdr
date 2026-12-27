import logging

from cmdr.experimental import LoggedRegistry, command_catalog, render_registry

registry = LoggedRegistry(logging.getLogger("cmdr.examples"))


@registry.define(description="Greet someone", aliases=("hi",))
def greet(name: str) -> str:
    return f"Hello, {name}!"


print(render_registry(registry, color=True))
print("catalog:", command_catalog(registry))
print("call:", registry.invoke("hi", name="Ana"))
