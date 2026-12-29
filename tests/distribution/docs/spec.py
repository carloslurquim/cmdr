"""Checks for the Markdown documentation sources and MkDocs configuration."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DOCS = ROOT / "docs"
CONFIG = ROOT / "mkdocs.yml"


def check_pages_are_plain_markdown() -> None:
    pages = sorted(DOCS.glob("*.md"))
    names = {page.stem for page in pages}
    assert names == {
        "api",
        "experimental",
        "index",
        "performance",
        "patterns",
        "quickstart",
    }
    assert not list(DOCS.glob("*.mdx"))
    for page in pages:
        assert not page.read_text(encoding="utf-8").startswith("---\n")


def check_internal_links_resolve() -> None:
    for page in DOCS.glob("*.md"):
        text = page.read_text(encoding="utf-8")
        for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            path = target.split("#", 1)[0]
            if path:
                assert (DOCS / path).is_file(), f"{page.name}: broken link {target}"


def check_mkdocs_config_matches_pages() -> None:
    config = CONFIG.read_text(encoding="utf-8")
    assert "name: material" in config
    assert "- search" in config
    nav_targets = re.findall(r":\s+(\S+\.md)\s*$", config, flags=re.MULTILINE)
    assert nav_targets
    assert all((DOCS / target).is_file() for target in nav_targets)
    assert set(nav_targets) == {page.name for page in DOCS.glob("*.md")}


def check_no_legacy_generator_references() -> None:
    for path in (ROOT / "README.md", ROOT / "pyproject.toml", CONFIG):
        assert "build_docs" not in path.read_text(encoding="utf-8")


def check_custom_icons_are_wired() -> None:
    config = CONFIG.read_text(encoding="utf-8")
    assert "custom_dir: overrides" in config
    icons = ROOT / "overrides" / ".icons" / "custom"
    assert {path.stem for path in icons.glob("*.svg")} >= {
        "github",
        "menu",
        "moon",
        "search",
        "sun",
        "terminal",
    }
    for path in icons.glob("*.svg"):
        assert 'stroke="currentColor"' in path.read_text(encoding="utf-8")
