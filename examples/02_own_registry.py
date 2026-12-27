from cmdr import Registry

registry = Registry()


@registry.define(description="Add numbers", aliases=("sum",))
def add(a: int, b: int = 1) -> int:
    return a + b


print("names:", registry.names())
print("by name:", registry.invoke("add", a=2))
print("by alias:", registry.invoke("sum", a=4, b=6))
print("description:", registry.get("add").description)
