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
FAVICON = (
    '<link rel="icon" href="data:image/svg+xml,'
    "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
    "%3Ctext y='26' font-size='26'%3E%F0%9F%8C%B8%3C/text%3E%3C/svg%3E\">"
)


def project_version() -> str:
    """Return the version declared in pyproject.toml."""
    with (ROOT / "pyproject.toml").open("rb") as stream:
        return str(tomllib.load(stream)["project"]["version"])


@dataclass(frozen=True, slots=True)
class Page:
    """One parsed documentation page."""

    path: Path
    filename: str
    title: str
    description: str
    order: int
    body: str


@dataclass(frozen=True, slots=True)
class Heading:
    """One heading used in the table of contents."""

    text: str
    anchor: str
    level: int


def slugify(text: str) -> str:
    """Return a stable anchor for a heading."""
    slug = re.sub(r"[^a-z0-9]+", "-", clean_text(text).lower()).strip("-")
    return slug or "section"


def clean_text(text: str) -> str:
    """Remove inline markdown markers from heading labels."""
    return re.sub(r"[`*_]", "", text)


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
    try:
        order = int(metadata["order"])
    except KeyError as error:
        raise ValueError(f"{path.name}: missing order") from error
    filename = "index.html" if path.stem == "index" else f"{path.stem}.html"
    return Page(
        path=path,
        filename=filename,
        title=metadata["title"],
        description=metadata["description"],
        order=order,
        body=body.lstrip("\n"),
    )


def load_pages() -> list[Page]:
    """Load and sort all documentation pages."""
    pages = (parse_page(path) for path in DOCS.glob("*.mdx"))
    return sorted(pages, key=lambda page: page.order)


def walk_tokens(tokens: object) -> Iterator[Any]:
    """Yield markdown tokens, including nested inline tokens."""
    if isinstance(tokens, list):
        for token in tokens:
            yield token
            children = getattr(token, "children", None)
            yield from walk_tokens(children)


def markdown() -> MarkdownIt:
    """Return the markdown renderer used for documentation."""
    parser = MarkdownIt("commonmark", {"html": False, "linkify": False})
    parser.enable("table")
    return parser


def render_body(page: Page, pages: list[Page]) -> tuple[str, list[Heading]]:
    """Render body HTML, rewrite MDX links, and collect headings."""
    parser = markdown()
    tokens: object = parser.parse(page.body)
    headings: list[Heading] = []
    seen: set[str] = set()
    targets = {f"{candidate.stem}.mdx" for candidate in DOCS.glob("*.mdx")}

    for index, token in enumerate(tokens):
        if token.type == "heading_open":
            title = tokens[index + 1].content
            anchor = slugify(title)
            unique = anchor
            suffix = 2
            while unique in seen:
                unique = f"{anchor}-{suffix}"
                suffix += 1
            seen.add(unique)
            token.attrSet("id", unique)
            token.attrSet("class", "doc-heading")
            headings.append(
                Heading(text=clean_text(title), anchor=unique, level=int(token.tag[1]))
            )

    for token in walk_tokens(tokens):
        if token.type == "link_open":
            value: object = token.attrGet("href")
            if not isinstance(value, str):
                continue
            href: str = value
            target, separator, fragment = href.partition("#")
            if target.endswith(".mdx"):
                if target not in targets:
                    raise ValueError(f"{page.path.name}: broken link {href}")
                replacement = target[:-4] + ".html"
                suffix = f"#{fragment}" if separator else ""
                token.attrSet("href", replacement + suffix)

    return parser.renderer.render(tokens, parser.options, {}), headings


def navigation(pages: list[Page], current: Page) -> str:
    """Render the automatic documentation navigation."""
    links: list[str] = []
    for page in pages:
        search = " ".join((page.title, page.description)).lower()
        active = ' aria-current="page"' if page.filename == current.filename else ""
        links.append(
            f'<a href="{html.escape(page.filename)}" '
            f'data-search="{html.escape(search)}"{active}>'
            f"{html.escape(page.title)}</a>"
        )
    return "\n".join(links)


def table_of_contents(headings: list[Heading]) -> str:
    """Render the current page table of contents."""
    return "\n".join(
        f'<a class="toc-{heading.level}" href="#{html.escape(heading.anchor)}">'
        f"{html.escape(heading.text)}</a>"
        for heading in headings
        if heading.level in (2, 3)
    )


def page_html(page: Page, pages: list[Page], body: str, headings: list[Heading]) -> str:
    """Render one complete documentation page."""
    title = html.escape(page.title)
    description = html.escape(page.description)
    version = project_version()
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
  <header class="masthead">
    <a class="brand" href="index.html">cmdr<span> · docs</span></a>
    <p>Small, typed command registry for Python functions.</p>
  </header>
  <div class="layout">
    <nav class="sidebar" aria-label="Documentation">
      <label class="search-label" for="search">Filter pages</label>
      <input id="search" type="search" placeholder="Filter pages…" autocomplete="off">
      <div class="nav-links">
{navigation(pages, page)}
      </div>
      <p class="nav-empty" hidden>No matching pages.</p>
    </nav>
    <main id="content">
      <article class="doc">
{body}
      </article>
      <footer>
        <span>cmdr {version} · MIT</span>
        <span><a href="https://github.com/carloslurquim/cmdr">Repository</a> · <a href="https://pypi.org/project/cmdr-registry/">PyPI</a></span>
      </footer>
    </main>
    <aside class="toc" aria-label="On this page">
      <p>On this page</p>
{table_of_contents(headings)}
    </aside>
  </div>
</body>
</html>
"""


CSS = """\
:root {
  color-scheme: light;
  --bg: #fdf9f8;
  --paper: #fffdfc;
  --ink: #332f33;
  --muted: #786d72;
  --line: #eadfdc;
  --accent: #b65565;
  --accent-soft: #f5e3e6;
  --code: #f6f0ef;
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  background: radial-gradient(circle at 90% 0, #fbeef0 0, transparent 24rem), var(--bg);
  color: var(--ink);
  font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
  font-size: 1rem;
  line-height: 1.75;
}
a { color: var(--accent); text-decoration-thickness: 1px; text-underline-offset: 3px; }
a:hover { color: #8f3547; }
.skip {
  position: absolute;
  left: -10rem;
  background: var(--paper);
  padding: .5rem 1rem;
  z-index: 10;
}
.skip:focus { left: 1rem; top: 1rem; }
.masthead {
  max-width: 72rem;
  margin: 0 auto;
  padding: 2.5rem 1.5rem 1.5rem;
  border-bottom: 1px solid var(--line);
  animation: rise .5s ease-out both;
}
.brand {
  display: inline-block;
  font-family: Georgia, "Times New Roman", serif;
  font-size: 1.8rem;
  text-decoration: none;
  color: var(--ink);
}
.brand span { color: var(--accent); font-size: 1rem; }
.masthead p { margin: .25rem 0 0; color: var(--muted); }
.layout {
  max-width: 72rem;
  margin: 0 auto;
  padding: 2rem 1.5rem 4rem;
  display: grid;
  grid-template-columns: 14rem minmax(0, 1fr) 11rem;
  gap: 2.5rem;
  align-items: start;
}
.sidebar, .toc {
  position: sticky;
  top: 1.5rem;
  font-size: .92rem;
}
.search-label { display: block; color: var(--muted); margin-bottom: .35rem; }
.sidebar input {
  width: 100%;
  padding: .5rem .7rem;
  border: 1px solid var(--line);
  border-radius: .5rem;
  background: var(--paper);
  color: var(--ink);
  font: inherit;
}
.nav-links { display: grid; gap: .25rem; margin-top: .8rem; }
.nav-links a, .toc a {
  display: block;
  padding: .3rem .55rem;
  border-radius: .4rem;
  color: var(--muted);
  text-decoration: none;
  transition: background .2s ease, color .2s ease, transform .2s ease;
}
.nav-links a:hover, .toc a:hover {
  background: var(--accent-soft);
  color: var(--accent);
  transform: translateX(2px);
}
.nav-links a[aria-current="page"] {
  color: var(--accent);
  background: var(--accent-soft);
}
.nav-empty { color: var(--muted); }
.toc { border-left: 1px solid var(--line); padding-left: 1rem; }
.toc p { margin: 0 0 .5rem; color: var(--muted); font-weight: 600; }
.toc-3 { padding-left: 1rem; font-size: .86rem; }
.doc {
  min-width: 0;
  background: var(--paper);
  border: 1px solid var(--line);
  border-radius: 1rem;
  padding: clamp(1.5rem, 4vw, 3rem);
  box-shadow: 0 12px 40px rgba(80, 50, 60, .05);
  animation: rise .6s ease-out both;
}
.doc h1, .doc h2, .doc h3 {
  font-family: Georgia, "Times New Roman", serif;
  line-height: 1.25;
  color: #2c2529;
  scroll-margin-top: 1.5rem;
}
.doc h1 { font-size: clamp(2rem, 5vw, 2.8rem); margin: 0 0 1rem; }
.doc h2 { font-size: 1.6rem; margin: 2.5rem 0 .75rem; }
.doc h3 { font-size: 1.25rem; margin: 1.8rem 0 .5rem; }
.doc p, .doc ul, .doc ol { overflow-wrap: anywhere; }
.doc code {
  background: var(--code);
  padding: .14rem .35rem;
  border-radius: .35rem;
  font-size: .9em;
}
.doc pre {
  position: relative;
  overflow-x: auto;
  background: #2f2a2e;
  color: #f9eef0;
  padding: 1.1rem;
  border-radius: .75rem;
  line-height: 1.55;
}
.doc pre code { background: transparent; padding: 0; color: inherit; }
.copy {
  position: absolute;
  top: .5rem;
  right: .5rem;
  border: 1px solid #655b60;
  border-radius: .4rem;
  background: #3c353a;
  color: #f9eef0;
  font: inherit;
  font-size: .75rem;
  padding: .15rem .5rem;
  cursor: pointer;
  opacity: 0;
  transition: opacity .2s ease;
}
.doc pre:hover .copy, .copy:focus { opacity: 1; }
.doc table {
  display: block;
  width: 100%;
  overflow-x: auto;
  border-collapse: collapse;
  margin: 1.2rem 0;
}
.doc th, .doc td {
  border-bottom: 1px solid var(--line);
  padding: .6rem .8rem;
  text-align: left;
  min-width: 9rem;
}
.doc th { color: var(--accent); font-weight: 600; }
.doc blockquote {
  margin: 1.5rem 0;
  padding: .2rem 1rem;
  border-left: 3px solid var(--accent);
  background: var(--accent-soft);
}
footer {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: .5rem 1rem;
  margin-top: 2rem;
  color: var(--muted);
  font-size: .85rem;
}
@keyframes rise {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: none; }
}
@media (max-width: 1100px) {
  .layout { grid-template-columns: 12rem minmax(0, 1fr); }
  .toc { display: none; }
}
@media (max-width: 760px) {
  .masthead { padding-top: 1.5rem; }
  .layout { display: block; padding: 1rem 1rem 3rem; }
  .sidebar { position: static; margin-bottom: 1.5rem; }
  .nav-links { display: flex; overflow-x: auto; gap: .35rem; padding-bottom: .5rem; }
  .nav-links a { white-space: nowrap; border: 1px solid var(--line); }
  .doc { padding: 1.25rem; border-radius: .75rem; }
}
@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto; }
  *, *::before, *::after { animation: none !important; transition: none !important; }
}
"""


JS = """\
const filter = document.getElementById('search');
const links = [...document.querySelectorAll('.nav-links a')];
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
    if (empty) empty.hidden = shown !== 0;
  });
}
for (const block of document.querySelectorAll('.doc pre')) {
  const button = document.createElement('button');
  button.className = 'copy';
  button.type = 'button';
  button.textContent = 'Copy';
  button.addEventListener('click', async () => {
    await navigator.clipboard.writeText(block.querySelector('code').textContent);
    button.textContent = 'Copied';
    setTimeout(() => { button.textContent = 'Copy'; }, 1200);
  });
  block.appendChild(button);
}
"""


def build_site(destination: Path) -> list[Page]:
    """Build the whole documentation site into ``destination``."""
    pages = load_pages()
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    (destination / "assets").mkdir()

    for page in pages:
        body, headings = render_body(page, pages)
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
    parser.add_argument("--check", action="store_true", help="verify generated output")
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
