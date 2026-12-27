"""Build the static cmdr documentation site from MDX pages."""

from __future__ import annotations

import argparse
import html
import re
import shutil
import tempfile
import tomllib
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
SITE = ROOT / "site"
BASE_URL = "https://carloslurquim.github.io/cmdr/"
REPOSITORY = "https://github.com/carloslurquim/cmdr"
PYPI = "https://pypi.org/project/cmdr-registry/"

ICON_PATHS: dict[str, tuple[str, ...]] = {
    "spark": (
        '<path d="M12 2l1.8 6.2L20 10l-6.2 1.8L12 18l-1.8-6.2L4 10z"/>',
        '<path d="M19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2z"/>',
    ),
    "book": (
        '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/>',
        '<path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5z"/>',
    ),
    "rocket": (
        '<path d="M4.5 16.5c-1.5 1.3-2 4-2 4s2.7-.5 4-2z"/>',
        '<path d="M12 15l-3-3c1.5-5.5 5-10 10-11 1 5-3.5 8.5-9 10z"/>',
        '<circle cx="15" cy="9" r="1.5"/>',
    ),
    "code": (
        '<path d="M8 18l-6-6 6-6"/>',
        '<path d="M16 6l6 6-6 6"/>',
        '<path d="M14 4l-4 16"/>',
    ),
    "layers": (
        '<path d="M12 2l9 5-9 5-9-5z"/>',
        '<path d="M3 12l9 5 9-5"/>',
        '<path d="M3 17l9 5 9-5"/>',
    ),
    "flask": (
        '<path d="M9 3h6"/>',
        '<path d="M10 3v6L4.5 19h15L14 9V3"/>',
        '<path d="M7 15h10"/>',
    ),
    "gauge": (
        '<path d="M12 21a9 9 0 1 1 9-9"/>',
        '<path d="M12 12l5-4"/>',
        '<path d="M3 12h2"/><path d="M19 12h2"/>',
    ),
    "search": (
        '<circle cx="11" cy="11" r="7"/>',
        '<path d="M20 20l-4-4"/>',
    ),
    "github": (
        '<path d="M9 19c-4.3 1.4-4.3-2.5-6-3"/>',
        '<path d="M15 22v-3.9a3.4 3.4 0 0 0-.9-2.6"/>',
        '<path d="M18.2 8.8c0 5.2-3.1 6.4-6.1 6.7"/>',
        '<path d="M8.8 4.5a12.3 12.3 0 0 1 6.4 0"/>',
    ),
    "box": (
        '<path d="M21 8l-9-5-9 5 9 5 9-5z"/>',
        '<path d="M3 8v8l9 5 9-5V8"/>',
        '<path d="M12 13v8"/>',
    ),
    "chevron": ('<path d="M9 18l6-6-6-6"/>',),
    "arrow": ('<path d="M5 12h14"/>', '<path d="M13 6l6 6-6 6"/>'),
}


@dataclass(frozen=True, slots=True)
class Page:
    """One parsed documentation page."""

    path: Path
    filename: str
    title: str
    description: str
    order: int
    section: str
    icon: str
    body: str


@dataclass(frozen=True, slots=True)
class Heading:
    """One heading used in the table of contents."""

    text: str
    anchor: str
    level: int


def project_version() -> str:
    """Return the version declared in pyproject.toml."""
    with (ROOT / "pyproject.toml").open("rb") as stream:
        return str(tomllib.load(stream)["project"]["version"])


def icon(name: str, *, css: str = "icon") -> str:
    """Return an inline SVG icon without external assets."""
    paths = "".join(ICON_PATHS.get(name, ICON_PATHS["book"]))
    return (
        f'<svg class="{css}" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true">{paths}</svg>'
    )


def clean_text(text: str) -> str:
    """Remove inline markdown markers from heading labels."""
    return re.sub(r"[`*_]", "", text)


def slugify(text: str) -> str:
    """Return a stable anchor for a heading."""
    slug = re.sub(r"[^a-z0-9]+", "-", clean_text(text).lower())
    return slug.strip("-") or "section"


def parse_page(path: Path) -> Page:
    """Parse frontmatter and body from one MDX file."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError(f"{path.name}: missing frontmatter")
    frontmatter, body = text[4:].split("\n---\n", 1)
    metadata: dict[str, str] = {}
    for line in frontmatter.splitlines():
        key, separator, value = line.partition(":")
        if not separator:
            raise ValueError(f"{path.name}: invalid frontmatter line {line!r}")
        metadata[key.strip()] = value.strip().strip('"')
    for key in ("title", "description", "order"):
        if not metadata.get(key):
            raise ValueError(f"{path.name}: missing {key}")
    section = metadata.get("section", "Guide")
    icon_name = metadata.get("icon", "book")
    if icon_name not in ICON_PATHS:
        raise ValueError(f"{path.name}: unknown icon {icon_name!r}")
    filename = "index.html" if path.stem == "index" else f"{path.stem}.html"
    return Page(
        path=path,
        filename=filename,
        title=metadata["title"],
        description=metadata["description"],
        order=int(metadata["order"]),
        section=section,
        icon=icon_name,
        body=body.lstrip("\n"),
    )


def load_pages() -> list[Page]:
    """Load and sort all documentation pages."""
    pages = (parse_page(path) for path in DOCS.glob("*.mdx"))
    return sorted(pages, key=lambda page: page.order)


FAVICON = (
    '<link rel="icon" href="data:image/svg+xml,'
    "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
    "%3Ctext y='26' font-size='26'%3E%F0%9F%8C%B8%3C/text%3E%3C/svg%3E\">"
)


def markdown() -> MarkdownIt:
    """Return the markdown renderer used for documentation."""
    parser = MarkdownIt("commonmark", {"html": False, "linkify": False})
    parser.enable("table")
    return parser


def walk_tokens(tokens: object) -> Iterator[Any]:
    """Yield markdown tokens, including nested inline tokens."""
    if isinstance(tokens, list):
        for token in tokens:
            yield token
            yield from walk_tokens(getattr(token, "children", None))


def heading_entries(page: Page) -> list[Heading]:
    """Collect heading labels and anchors for one page."""
    tokens = markdown().parse(page.body)
    headings: list[Heading] = []
    seen: set[str] = set()
    for index, token in enumerate(tokens):
        if token.type != "heading_open":
            continue
        title = clean_text(tokens[index + 1].content)
        anchor = slugify(title)
        unique = anchor
        suffix = 2
        while unique in seen:
            unique = f"{anchor}-{suffix}"
            suffix += 1
        seen.add(unique)
        headings.append(Heading(title, unique, int(token.tag[1])))
    return headings


def anchor_map(pages: list[Page]) -> dict[str, set[str]]:
    """Return valid anchors for every page."""
    return {
        page.path.stem: {item.anchor for item in heading_entries(page)}
        for page in pages
    }


def strip_intro(tokens: list[Any]) -> list[Any]:
    """Remove the first heading and paragraph from the home page."""
    remaining = tokens
    for token_type in ("heading_open", "paragraph_open"):
        if not remaining or remaining[0].type != token_type:
            break
        close_type = token_type.replace("_open", "_close")
        for index, token in enumerate(remaining):
            if token.type == close_type:
                remaining = remaining[index + 1 :]
                break
    return remaining


def render_body(
    page: Page, *, anchors: dict[str, set[str]], drop_intro: bool = False
) -> tuple[str, list[Heading]]:
    """Render body HTML, rewrite links, and collect headings."""
    parser = markdown()
    tokens: list[Any] = parser.parse(page.body)
    if drop_intro:
        tokens = strip_intro(tokens)
    headings = [
        heading
        for heading in heading_entries(page)
        if not drop_intro or heading.level != 1
    ]
    heading_indexes = [
        index for index, token in enumerate(tokens) if token.type == "heading_open"
    ]
    for heading, index in zip(headings, heading_indexes, strict=True):
        token = tokens[index]
        token.attrSet("id", heading.anchor)
        token.attrSet("class", "doc-heading")

    for token in walk_tokens(tokens):
        if token.type != "link_open":
            continue
        value: object = token.attrGet("href")
        if not isinstance(value, str):
            continue
        href: str = value
        target, separator, fragment = href.partition("#")
        if target.endswith(".mdx"):
            stem = Path(target).stem
            if stem not in anchors:
                raise ValueError(f"{page.path.name}: broken link {href}")
            if separator and fragment and fragment not in anchors[stem]:
                raise ValueError(f"{page.path.name}: broken anchor {href}")
            suffix = f"#{fragment}" if separator else ""
            token.attrSet("href", target[:-4] + ".html" + suffix)
            token.attrJoin("class", "doc-link")
        elif href.startswith("#") and href[1:] not in anchors[page.path.stem]:
            raise ValueError(f"{page.path.name}: broken anchor {href}")
        elif href.startswith(("http://", "https://")):
            token.attrJoin("class", "external-link")

    return parser.renderer.render(tokens, parser.options, {}), headings


def navigation(pages: list[Page], current: Page) -> str:
    """Render grouped navigation generated from MDX frontmatter."""
    groups: dict[str, list[str]] = {}
    for page in pages:
        search = " ".join((page.title, page.description)).lower()
        active = ' aria-current="page"' if page.filename == current.filename else ""
        groups.setdefault(page.section, []).append(
            f'<a href="{html.escape(page.filename)}" '
            f'data-search="{html.escape(search)}"{active}>'
            f"{icon(page.icon)}<span>{html.escape(page.title)}</span></a>"
        )
    sections: list[str] = []
    for section, links in groups.items():
        sections.append(
            f'<div class="nav-group" data-section="{html.escape(section.lower())}">'
            f'<p class="nav-section">{html.escape(section)}</p>'
            f"{''.join(links)}</div>"
        )
    return "\n".join(sections)


def top_navigation(pages: list[Page]) -> str:
    """Render top navigation from the same pages as the sidebar."""
    links = [
        f'<a href="{html.escape(page.filename)}">{html.escape(page.title)}</a>'
        for page in pages
        if page.filename != "index.html"
    ]
    return "\n".join(links)


def cards(pages: list[Page]) -> str:
    """Render automatic guide cards for the home page."""
    items = [
        f'<a class="card" href="{html.escape(page.filename)}">'
        f'<span class="card-icon">{icon(page.icon)}</span>'
        f"<span><strong>{html.escape(page.title)}</strong>"
        f"<small>{html.escape(page.description)}</small></span>"
        f"{icon('chevron', css='icon card-chevron')}</a>"
        for page in pages
        if page.filename != "index.html"
    ]
    return "\n".join(items)


def pager(pages: list[Page], current: Page) -> str:
    """Render previous and next page links."""
    index = next(
        number for number, page in enumerate(pages) if page.filename == current.filename
    )
    items: list[str] = []
    if index > 0:
        previous = pages[index - 1]
        items.append(
            f'<a class="pager-link" href="{html.escape(previous.filename)}">'
            f"{icon('chevron', css='icon pager-prev')}"
            "<span><small>Previous</small>"
            f"<strong>{html.escape(previous.title)}</strong></span></a>"
        )
    if index + 1 < len(pages):
        following = pages[index + 1]
        items.append(
            f'<a class="pager-link pager-next" '
            f'href="{html.escape(following.filename)}">'
            "<span><small>Next</small>"
            f"<strong>{html.escape(following.title)}</strong></span>"
            f"{icon('chevron')}</a>"
        )
    return "\n".join(items)


def breadcrumbs(page: Page) -> str:
    """Render a simple breadcrumb line."""
    if page.filename == "index.html":
        return '<a href="index.html">Docs</a>'
    return (
        '<a href="index.html">Docs</a>'
        f"{icon('chevron', css='icon crumb')}"
        f"<span>{html.escape(page.title)}</span>"
    )


def hero(page: Page, pages: list[Page]) -> str:
    """Render the home page hero, actions, and guide cards."""
    version = project_version()
    return f"""<section class="hero">
  <span class="eyebrow">{icon("spark")} Typed command registry</span>
  <h1>{html.escape(page.title)}</h1>
  <p>{html.escape(page.description)}</p>
  <div class="hero-actions">
    <a class="button primary" href="quickstart.html">
      Get started {icon("arrow")}</a>
    <a class="button secondary" href="api.html">API reference</a>
  </div>
  <div class="facts">
    <span><strong>{version}</strong> release</span>
    <span><strong>Python 3.12+</strong></span>
    <span><strong>0</strong> runtime dependencies</span>
  </div>
</section>
<section class="explore">
  <h2>Explore the docs</h2>
  <div class="cards">{cards(pages)}</div>
</section>"""


def page_html(page: Page, pages: list[Page], body: str, headings: list[Heading]) -> str:
    """Render one complete documentation page."""
    title = html.escape(page.title)
    description = html.escape(page.description)
    version = project_version()
    article = f'<article class="doc">\n{body}\n</article>'
    main_content = article
    if page.filename == "index.html":
        main_content = hero(page, pages) + article
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{description}">
  <meta name="color-scheme" content="light">
  <title>{title} · cmdr</title>
  {FAVICON}
  <link rel="canonical" href="{BASE_URL}{page.filename}">
  <link rel="stylesheet" href="assets/docs.css">
  <script src="assets/docs.js" defer></script>
</head>
<body>
  <a class="skip" href="#content">Skip to content</a>
  <header class="topbar">
    <div class="topbar-inner">
      <a class="brand" href="index.html">
        {icon("spark")}<span>cmdr</span><em>docs</em></a>
      <nav class="topnav" aria-label="Primary">{top_navigation(pages)}</nav>
      <div class="top-actions">
        <a class="icon-link" href="{REPOSITORY}" aria-label="Repository">
          {icon("github")}</a>
        <a class="icon-link" href="{PYPI}" aria-label="PyPI">{icon("box")}</a>
        <span class="version">v{version}</span>
      </div>
    </div>
  </header>
  <div class="shell">
    <aside class="sidebar" aria-label="Documentation">
      <label class="search" for="search">
        {icon("search")}
        <input id="search" type="search" placeholder="Filter pages…"
               autocomplete="off">
      </label>
      <div class="nav-links">
{navigation(pages, page)}
      </div>
      <p class="nav-empty" hidden>No matching pages.</p>
      <div class="sidebar-foot">MIT licensed · Python 3.12+</div>
    </aside>
    <main id="content" class="main">
      <div class="breadcrumbs">{breadcrumbs(page)}</div>
{main_content}
      <nav class="pager" aria-label="Page navigation">{pager(pages, page)}</nav>
      <footer>
        <span>cmdr {version} · MIT</span>
        <span><a href="{REPOSITORY}">Repository</a> ·
              <a href="{PYPI}">PyPI</a></span>
      </footer>
    </main>
    <aside class="toc" aria-label="On this page">
      <p>{icon("book")} On this page</p>
{table_of_contents(headings)}
    </aside>
  </div>
</body>
</html>
"""


def table_of_contents(headings: list[Heading]) -> str:
    """Render the current page table of contents."""
    return "\n".join(
        f'<a class="toc-{heading.level}" href="#{html.escape(heading.anchor)}">'
        f"{html.escape(heading.text)}</a>"
        for heading in headings
        if heading.level in (2, 3)
    )


CSS = """\
:root {
  color-scheme: light;
  --bg: #f8fafc;
  --paper: #ffffff;
  --ink: #1f2937;
  --muted: #64748b;
  --line: #e5e7eb;
  --accent: #b65565;
  --accent-dark: #8f3547;
  --accent-soft: #f5e3e6;
  --code: #f1f5f9;
  --topbar-height: 4rem;
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font-family: Inter, ui-sans-serif, system-ui, sans-serif;
  font-size: .95rem;
  line-height: 1.7;
  -webkit-font-smoothing: antialiased;
}
a { color: var(--accent-dark); text-underline-offset: 3px; }
a:hover { color: var(--accent); }
.icon { width: 1.05rem; height: 1.05rem; flex: none; vertical-align: middle; }
.skip {
  position: absolute;
  left: -100vw;
  z-index: 100;
  background: var(--paper);
  padding: .5rem 1rem;
}
.skip:focus { left: 1rem; top: 1rem; }
:focus-visible { outline: 3px solid var(--accent-soft); outline-offset: 2px; }
.topbar {
  position: sticky;
  top: 0;
  z-index: 50;
  height: var(--topbar-height);
  border-bottom: 1px solid var(--line);
  background: rgba(255, 255, 255, .92);
  backdrop-filter: blur(10px);
}
.topbar-inner {
  max-width: 90rem;
  height: 100%;
  margin: 0 auto;
  padding: 0 1.5rem;
  display: flex;
  align-items: center;
  gap: 1.5rem;
}
.brand {
  display: inline-flex;
  align-items: center;
  gap: .5rem;
  color: var(--ink);
  font-family: Georgia, "Times New Roman", serif;
  font-size: 1.3rem;
  font-weight: 700;
  text-decoration: none;
}
.brand .icon { color: var(--accent); width: 1.3rem; height: 1.3rem; }
.brand em {
  padding: .1rem .4rem;
  border-radius: .35rem;
  background: var(--accent-soft);
  color: var(--accent-dark);
  font-family: inherit;
  font-size: .72rem;
  font-style: normal;
}
.topnav {
  display: flex;
  align-items: center;
  gap: 1rem;
  overflow-x: auto;
  flex: 1;
  scrollbar-width: none;
}
.topnav::-webkit-scrollbar { display: none; }
.topnav a {
  color: var(--muted);
  font-size: .9rem;
  text-decoration: none;
  white-space: nowrap;
}
.topnav a:hover { color: var(--accent-dark); }
.top-actions { display: flex; align-items: center; gap: .6rem; }
.icon-link {
  display: grid;
  place-items: center;
  width: 2rem;
  height: 2rem;
  border: 1px solid var(--line);
  border-radius: .5rem;
  color: var(--muted);
}
.icon-link:hover { border-color: var(--accent); color: var(--accent-dark); }
.version {
  padding: .15rem .5rem;
  border-radius: 999px;
  background: var(--accent-soft);
  color: var(--accent-dark);
  font-size: .75rem;
  font-weight: 700;
}
.shell {
  max-width: 90rem;
  margin: 0 auto;
  padding: 1.75rem 1.5rem 4rem;
  display: grid;
  grid-template-columns: 15rem minmax(0, 1fr) 13rem;
  gap: 2.25rem;
  align-items: start;
}
.sidebar, .toc {
  position: sticky;
  top: calc(var(--topbar-height) + 1.5rem);
}
.sidebar { font-size: .9rem; }
.search {
  display: flex;
  align-items: center;
  gap: .5rem;
  padding: .45rem .65rem;
  border: 1px solid var(--line);
  border-radius: .55rem;
  background: var(--paper);
  color: var(--muted);
}
.search:focus-within { border-color: var(--accent); }
.search input {
  width: 100%;
  border: 0;
  outline: 0;
  color: var(--ink);
  font: inherit;
  background: transparent;
}
.nav-group { margin-top: 1.25rem; }
.nav-section {
  margin: 0 0 .4rem;
  color: var(--muted);
  font-size: .7rem;
  font-weight: 800;
  letter-spacing: .08em;
  text-transform: uppercase;
}
.nav-links a {
  display: flex;
  align-items: center;
  gap: .55rem;
  padding: .38rem .55rem;
  border-radius: .5rem;
  color: var(--muted);
  text-decoration: none;
  transition: background .18s ease, color .18s ease, transform .18s ease;
}
.nav-links a:hover {
  background: var(--accent-soft);
  color: var(--accent-dark);
  transform: translateX(2px);
}
.nav-links a[aria-current="page"] {
  background: var(--accent-soft);
  color: var(--accent-dark);
  font-weight: 650;
}
.nav-empty { color: var(--muted); }
.sidebar-foot { margin-top: 2rem; color: var(--muted); font-size: .75rem; }
.main { min-width: 0; }
.breadcrumbs {
  display: flex;
  align-items: center;
  gap: .35rem;
  margin-bottom: 1rem;
  color: var(--muted);
  font-size: .8rem;
}
.crumb { width: .8rem; height: .8rem; }
.hero {
  padding: clamp(1.5rem, 4vw, 3rem);
  border: 1px solid var(--line);
  border-radius: 1rem;
  background: linear-gradient(135deg, #fff 0%, #fff7f8 100%);
  animation: rise .45s ease-out both;
}
.eyebrow {
  display: inline-flex;
  align-items: center;
  gap: .4rem;
  color: var(--accent-dark);
  font-size: .78rem;
  font-weight: 700;
  letter-spacing: .04em;
  text-transform: uppercase;
}
.hero h1 {
  margin: .5rem 0;
  font-family: Georgia, "Times New Roman", serif;
  font-size: clamp(2.5rem, 6vw, 4rem);
  line-height: 1.1;
}
.hero p {
  max-width: 44rem;
  margin: 0;
  color: var(--muted);
  font-size: 1.05rem;
}
.hero-actions { display: flex; flex-wrap: wrap; gap: .75rem; margin-top: 1.5rem; }
.button {
  display: inline-flex;
  align-items: center;
  gap: .4rem;
  padding: .55rem 1rem;
  border: 1px solid var(--line);
  border-radius: .6rem;
  font-weight: 650;
  text-decoration: none;
  transition: transform .18s ease, box-shadow .18s ease;
}
.button:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 18px rgba(80, 50, 60, .1);
}
.button.primary {
  border-color: var(--accent);
  background: var(--accent);
  color: #fff;
}
.button.secondary { background: var(--paper); color: var(--ink); }
.facts {
  display: flex;
  flex-wrap: wrap;
  gap: .75rem 1.5rem;
  margin-top: 1.8rem;
  color: var(--muted);
  font-size: .82rem;
}
.facts strong { color: var(--ink); }
.explore { margin-top: 2rem; }
.explore h2 {
  font-family: Georgia, "Times New Roman", serif;
  font-size: 1.5rem;
}
.cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(15rem, 1fr));
  gap: 1rem;
}
.card {
  display: flex;
  align-items: flex-start;
  gap: .8rem;
  min-width: 0;
  padding: 1rem;
  border: 1px solid var(--line);
  border-radius: .8rem;
  background: var(--paper);
  color: var(--ink);
  text-decoration: none;
  transition: border-color .2s ease, transform .2s ease, box-shadow .2s ease;
}
.card:hover {
  border-color: var(--accent);
  transform: translateY(-3px);
  box-shadow: 0 10px 24px rgba(80, 50, 60, .08);
}
.card-icon {
  display: grid;
  place-items: center;
  width: 2rem;
  height: 2rem;
  border-radius: .5rem;
  background: var(--accent-soft);
  color: var(--accent-dark);
}
.card strong { display: block; }
.card small {
  display: block;
  margin-top: .2rem;
  color: var(--muted);
  line-height: 1.45;
}
.card-chevron { align-self: center; margin-left: auto; color: var(--muted); }
.doc {
  min-width: 0;
  padding: clamp(1.25rem, 3vw, 2.25rem);
  border: 1px solid var(--line);
  border-radius: .9rem;
  background: var(--paper);
  animation: rise .5s ease-out both;
}
.doc h1, .doc h2, .doc h3, .explore h2 {
  color: var(--ink);
  line-height: 1.3;
  scroll-margin-top: calc(var(--topbar-height) + 1rem);
}
.doc h1 {
  font-family: Georgia, "Times New Roman", serif;
  font-size: clamp(1.9rem, 4vw, 2.6rem);
}
.doc h2 { margin-top: 2.25rem; font-size: 1.45rem; }
.doc h3 { font-size: 1.15rem; }
.doc p, .doc ul, .doc ol, .doc td, .doc th { overflow-wrap: anywhere; }
.doc code {
  padding: .12rem .35rem;
  border-radius: .3rem;
  background: var(--code);
  font-size: .88em;
}
.doc pre {
  position: relative;
  overflow-x: auto;
  padding: 1rem;
  border-radius: .7rem;
  background: #1f2937;
  color: #f9fafb;
  line-height: 1.55;
}
.doc pre code { padding: 0; background: transparent; color: inherit; }
.copy {
  position: absolute;
  top: .5rem;
  right: .5rem;
  padding: .15rem .5rem;
  border: 1px solid #4b5563;
  border-radius: .4rem;
  background: #374151;
  color: #f9fafb;
  font: inherit;
  font-size: .72rem;
  cursor: pointer;
  opacity: 0;
  transition: opacity .18s ease;
}
.doc pre:hover .copy, .copy:focus { opacity: 1; }
.doc table {
  display: block;
  width: 100%;
  overflow-x: auto;
  border-collapse: collapse;
  margin: 1rem 0;
}
.doc th, .doc td {
  padding: .55rem .75rem;
  border-bottom: 1px solid var(--line);
  text-align: left;
  min-width: 8rem;
}
.doc th { color: var(--accent-dark); font-weight: 700; }
.doc blockquote {
  margin: 1.25rem 0;
  padding: .2rem 1rem;
  border-left: 3px solid var(--accent);
  background: var(--accent-soft);
}
.external-link::after { content: " ↗"; font-size: .8em; }
.toc {
  border-left: 1px solid var(--line);
  padding-left: 1rem;
  font-size: .82rem;
}
.toc p {
  display: flex;
  align-items: center;
  gap: .4rem;
  margin: 0 0 .5rem;
  font-weight: 700;
}
.toc a {
  display: block;
  padding: .25rem .4rem;
  border-radius: .35rem;
  color: var(--muted);
  text-decoration: none;
}
.toc a:hover, .toc a.active {
  background: var(--accent-soft);
  color: var(--accent-dark);
}
.toc-3 { padding-left: .9rem; }
.pager {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(12rem, 1fr));
  gap: .75rem;
  margin-top: 1.5rem;
}
.pager-link {
  display: flex;
  align-items: center;
  gap: .6rem;
  padding: .75rem;
  border: 1px solid var(--line);
  border-radius: .7rem;
  background: var(--paper);
  color: var(--ink);
  text-decoration: none;
}
.pager-link:hover { border-color: var(--accent); }
.pager-link small {
  display: block;
  color: var(--muted);
  font-size: .7rem;
  text-transform: uppercase;
}
.pager-link strong { display: block; font-size: .85rem; }
.pager-next { justify-content: flex-end; text-align: right; }
.pager-prev { transform: rotate(180deg); width: 1rem; }
footer {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: .5rem 1rem;
  margin-top: 1.5rem;
  color: var(--muted);
  font-size: .78rem;
}
@keyframes rise {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: none; }
}
@media (max-width: 1100px) {
  .shell { grid-template-columns: 14rem minmax(0, 1fr); }
  .toc { display: none; }
}
@media (max-width: 760px) {
  .topbar-inner { gap: .75rem; padding: 0 1rem; }
  .topnav { display: none; }
  .shell { display: block; padding: 1rem 1rem 3rem; }
  .sidebar { position: static; margin-bottom: 1rem; }
  .nav-links {
    display: flex;
    gap: .35rem;
    overflow-x: auto;
    margin-top: .6rem;
  }
  .nav-group { display: contents; }
  .nav-section { display: none; }
  .nav-links a { white-space: nowrap; border: 1px solid var(--line); }
  .hero { padding: 1.25rem; }
}
@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto; }
  *, *::before, *::after {
    animation: none !important;
    transition: none !important;
  }
}
"""


JS = """\
const filter = document.getElementById('search');
const links = [...document.querySelectorAll('.nav-links a')];
const groups = [...document.querySelectorAll('.nav-group')];
const empty = document.querySelector('.nav-empty');
if (filter) {
  filter.addEventListener('input', () => {
    const query = filter.value.trim().toLowerCase();
    let shown = 0;
    for (const link of links) {
      const match = !query || link.dataset.search.includes(query);
      link.hidden = !match;
      if (match) shown += 1;
    }
    for (const group of groups) {
      group.hidden = !group.querySelector('a:not([hidden])');
    }
    if (empty) empty.hidden = shown !== 0;
  });
}
for (const block of document.querySelectorAll('.doc pre')) {
  const button = document.createElement('button');
  button.className = 'copy';
  button.type = 'button';
  button.textContent = 'Copy';
  button.addEventListener('click', async () => {
    await navigator.clipboard.writeText(
      block.querySelector('code').textContent
    );
    button.textContent = 'Copied';
    setTimeout(() => { button.textContent = 'Copy'; }, 1200);
  });
  block.appendChild(button);
}
const tocLinks = [...document.querySelectorAll('.toc a')];
const headings = [...document.querySelectorAll('.doc-heading')];
if ('IntersectionObserver' in window && tocLinks.length) {
  const observer = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      for (const link of tocLinks) {
        link.classList.toggle('active', link.hash === '#' + entry.target.id);
      }
    }
  }, { rootMargin: '-80px 0px -70% 0px' });
  for (const heading of headings) observer.observe(heading);
}
"""


def build_site(destination: Path) -> list[Page]:
    """Build the whole documentation site into ``destination``."""
    pages = load_pages()
    anchors = anchor_map(pages)
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    (destination / "assets").mkdir()
    for page in pages:
        body, headings = render_body(
            page, anchors=anchors, drop_intro=page.filename == "index.html"
        )
        (destination / page.filename).write_text(
            page_html(page, pages, body, headings), encoding="utf-8"
        )
    (destination / "assets" / "docs.css").write_text(CSS, encoding="utf-8")
    (destination / "assets" / "docs.js").write_text(JS, encoding="utf-8")
    (destination / ".nojekyll").touch()
    return pages


def check_site(destination: Path) -> None:
    """Build into a temporary directory and require identical output."""
    with tempfile.TemporaryDirectory() as temporary:
        staged = Path(temporary) / "site"
        build_site(staged)
        expected = {
            path.relative_to(staged): path.read_bytes()
            for path in staged.rglob("*")
            if path.is_file()
        }
        actual = {
            path.relative_to(destination): path.read_bytes()
            for path in destination.rglob("*")
            if path.is_file()
        }
    if actual != expected:
        raise SystemExit("site/ is out of date; run tools/build_docs.py")


def main() -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify output")
    parser.add_argument("--out", type=Path, default=SITE, help="output directory")
    arguments = parser.parse_args()
    if arguments.check:
        check_site(arguments.out)
        print("docs: up to date")
    else:
        pages = build_site(arguments.out)
        print(f"docs: built {len(pages)} pages into {arguments.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
