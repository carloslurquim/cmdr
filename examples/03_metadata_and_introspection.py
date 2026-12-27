from cmdr import build_command


def scale(value: float, factor: float = 2.0) -> float:
    return value * factor


scaler = build_command(
    scale,
    description="Scale a value",
    aliases=("multiply",),
    tags=("math", "demo"),
    group="numbers",
)

print("call:", scaler(3.0, factor=4.0))
print("metadata:", scaler.name, scaler.aliases, scaler.tags, scaler.group)
print("signature:", scaler.signature)
print("parameters:", [parameter.name for parameter in scaler.parameters])
print("return annotation:", scaler.return_annotation)
