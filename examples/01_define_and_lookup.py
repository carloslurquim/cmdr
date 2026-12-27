from cmdr import define, get_command


@define(description="Greet someone", aliases=("hello",))
def greet(name: str) -> str:
    return f"Hello, {name}!"


print("direct call:", greet("Ana"))
print("alias call:", get_command("hello")("Bo"))
print("name:", greet.name)
print("aliases:", greet.aliases)
print("description:", greet.description)
