"""Checks for the generated documentation site."""

from __future__ import annotations

from pathlib import Path

from tools.build_docs import build_site, load_pages, parse_page


def check_frontmatter_and_order() -> None:
    pages = load_pages()
    assert [page.order for page in pages] == sorted(page.order for page in pages)
    assert all(page.title and page.description for page in pages)
    assert parse_page(Path("docs/index.mdx")).filename == "index.html"


def check_build_is_complete(tmp_path: Path) -> None:
    pages = build_site(tmp_path)
    for page in pages:
        assert (tmp_path / page.filename).is_file()
    assert (tmp_path / "assets" / "docs.css").is_file()
    assert (tmp_path / "assets" / "docs.js").is_file()
    assert (tmp_path / ".nojekyll").is_file()
    assert (tmp_path / "index.html").is_file()


def check_links_are_rewritten(tmp_path: Path) -> None:
    build_site(tmp_path)
    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert 'href="quickstart.html"' in html
    assert ".mdx" not in html


def check_docs_shell(tmp_path: Path) -> None:
    build_site(tmp_path)
    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert 'class="topbar"' in html
    assert 'class="hero"' in html
    assert 'class="card"' in html
    assert 'class="nav-group"' in html
    assert "<svg" in html
    assert 'aria-label="Repository"' in html


def check_sections_and_icons() -> None:
    pages = load_pages()
    assert {page.section for page in pages} >= {"Overview", "Reference", "Guides"}
    assert all(page.icon for page in pages)
