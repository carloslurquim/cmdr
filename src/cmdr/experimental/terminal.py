"""Terminal rendering for command listings."""

from __future__ import annotations

from cmdr.registry import Registry

__all__ = ["render_registry"]

_RESET = "\033[0m"
_CYAN = "\033[36m"
_DIM = "\033[2m"
_YELLOW = "\033[33m"


def _paint(text: str, code: str, enabled: bool) -> str:
    """Wrap text with an ANSI color code when enabled."""
    return f"{code}{text}{_RESET}" if enabled else text


def render_registry(
    registry: Registry, *, color: bool = False, include_hidden: bool = False
) -> str:
    """Render registered commands as an aligned, readable listing."""
    commands = tuple(
        command for command in registry.list() if include_hidden or not command.hidden
    )
    if not commands:
        return "No commands registered."

    names = tuple(" / ".join(command.metadata.all_names) for command in commands)
    width = max(len(name) for name in names)
    rows: list[str] = []
    for command, name in zip(commands, names, strict=True):
        flags: list[str] = []
        if command.deprecated:
            flags.append("deprecated")
        if command.hidden:
            flags.append("hidden")
        label = _paint(name.ljust(width), _CYAN, color)
        description = _paint(command.description or "-", _DIM, color)
        row = f"{label}  {description}"
        if flags:
            row += f"  {_paint('[' + ', '.join(flags) + ']', _YELLOW, color)}"
        rows.append(row)
    return "\n".join(rows)
