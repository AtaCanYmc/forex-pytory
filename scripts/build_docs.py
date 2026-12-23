"""Build docs/*.md into static HTML under site/docs/, failing on broken links."""

import html
import posixpath
import re
import shutil
import sys
import tomllib
from pathlib import Path
from urllib.parse import urldefrag

import markdown

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
OUT = ROOT / "site" / "docs"
SITE_URL = "https://atacanymc.com.tr/forex-pytory/docs/"
REPO_URL = "https://github.com/AtaCanYmc/forex-pytory"

# (group, [(source file, navigation label)]); order also drives previous/next.
NAV = [
    (
        "Start here",
        [
            ("index.md", "Overview"),
            ("getting-started.md", "Getting started"),
            ("data-model.md", "Data model and time"),
        ],
    ),
    (
        "Guides",
        [
            ("usage/cli.md", "Command line"),
            ("usage/library.md", "Python library"),
            ("usage/mcp.md", "MCP server"),
            ("intelligence.md", "History and surprise"),
        ],
    ),
    (
        "Reference",
        [
            ("scrapers.md", "Sources"),
            ("operations.md", "Running a collector"),
            ("contributing.md", "Contributing"),
        ],
    ),
]
PAGES = [page for _, pages in NAV for page in pages]

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title} | forex-pytory</title>
  <meta name="description" content="{description}">
  <meta property="og:title" content="{title} | forex-pytory">
  <meta property="og:description" content="{description}">
  <meta property="og:type" content="article">
  <link rel="canonical" href="{canonical}">
  <link rel="icon" type="image/svg+xml" href="{root}favicon.svg">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400..800&amp;display=swap">
  <link rel="stylesheet" href="{root}style.css">
</head>
<body>
  <a class="skip-link" href="#content">Skip to content</a>
  <header class="site-header">
    <div class="wrap header-inner">
      <a class="brand" href="{root}index.html"><img src="{root}favicon.svg" alt="" width="26" height="26">forex-pytory</a>
      <nav class="site-nav" aria-label="Main">
        <a href="{home}" aria-current="true">Docs</a>
        <a href="{root}terminal.html">Dataset</a>
        <a href="{repo}">GitHub</a>
      </nav>
    </div>
  </header>
  <div class="wrap docs-layout">
    <details class="docs-nav" open>
      <summary>Documentation menu</summary>
      <nav aria-label="Documentation">
{nav}
        <p class="docs-version">Version {version}</p>
      </nav>
    </details>
    <main id="content" class="prose">
{body}
      <nav class="page-turn" aria-label="Previous and next page">{turn}</nav>
      <p class="edit-link"><a href="{repo}/edit/main/docs/{source}">Edit this page on GitHub</a></p>
    </main>
    <aside class="page-toc">{toc}</aside>
  </div>
  <script src="{root}docs.js"></script>
</body>
</html>
"""


def out_name(source: str) -> str:
    return source.removesuffix(".md") + ".html"


def relative(target: str, source: str) -> str:
    return posixpath.relpath(target, posixpath.dirname(source) or ".")


def rewrite_links(body: str, source: str) -> str:
    """Point links between Markdown files at the generated HTML."""
    return re.sub(
        r'href="(?![a-z]+:|#)([^"#]+)\.md(#[^"]*)?"',
        lambda m: f'href="{m[1]}.html{m[2] or ""}"',
        body,
    )


def render_nav(source: str) -> str:
    lines = []
    for group, pages in NAV:
        lines.append(f"        <h2>{group}</h2>\n        <ul>")
        for page, label in pages:
            current = ' aria-current="page"' if page == source else ""
            href = relative(out_name(page), source)
            lines.append(f'          <li><a href="{href}"{current}>{label}</a></li>')
        lines.append("        </ul>")
    return "\n".join(lines)


def render_turn(source: str) -> str:
    index = [page for page, _ in PAGES].index(source)
    links = []
    for offset, word in ((-1, "Previous"), (1, "Next")):
        if 0 <= index + offset < len(PAGES):
            page, label = PAGES[index + offset]
            href = relative(out_name(page), source)
            rel = "prev" if offset < 0 else "next"
            links.append(f'<a rel="{rel}" href="{href}"><span>{word}</span>{label}</a>')
    return "".join(links)


def render_toc(tokens: list) -> str:
    items = [t for top in tokens for t in top["children"]]
    if len(items) < 2:
        return ""
    rows = "".join(f'<li><a href="#{t["id"]}">{t["name"]}</a></li>' for t in items)
    return f'<nav aria-label="On this page"><h2>On this page</h2><ul>{rows}</ul></nav>'


def render_page(source: str, version: str) -> str:
    md = markdown.Markdown(
        extensions=["tables", "fenced_code", "codehilite", "toc", "sane_lists"],
        extension_configs={"codehilite": {"guess_lang": False}},
    )
    body = rewrite_links(
        md.convert((DOCS / source).read_text(encoding="utf-8")), source
    )
    body = body.replace("<table>", '<div class="table-scroll"><table>').replace(
        "</table>", "</table></div>"
    )
    body = body.replace("<img ", '<img loading="lazy" ')
    intro = re.search(r"<p>(.*?)</p>", body, re.DOTALL)
    plain = re.sub(r"<[^>]+>", "", intro[1]) if intro else ""
    return TEMPLATE.format(
        title=md.toc_tokens[0]["name"],
        description=html.escape(html.unescape(" ".join(plain.split())), quote=True),
        canonical=SITE_URL + ("" if source == "index.md" else out_name(source)),
        root=relative("..", source) + "/",
        home=relative("index.html", source),
        repo=REPO_URL,
        nav=render_nav(source),
        version=version,
        body=body,
        turn=render_turn(source),
        toc=render_toc(md.toc_tokens),
        source=source,
    )


def check_links(site: Path) -> list[str]:
    """Return every local href/src in the site that does not resolve."""
    texts = {p.resolve(): p.read_text(encoding="utf-8") for p in site.rglob("*.html")}
    ids = {p: set(re.findall(r'\bid="([^"]+)"', t)) for p, t in texts.items()}
    errors = []
    for page, text in texts.items():
        for link in re.findall(r'(?:href|src|poster)="([^"]*)"', text):
            if re.match(r"[a-z]+:", link):
                continue
            path, anchor = urldefrag(html.unescape(link))
            target = (page.parent / path).resolve() if path else page
            if target.is_dir():
                target = target / "index.html"
            if not target.exists():
                errors.append(f"{page.relative_to(site)}: missing {link}")
            elif anchor and target in ids and anchor not in ids[target]:
                errors.append(f"{page.relative_to(site)}: missing anchor {link}")
    return errors


def main() -> int:
    sources = {p.relative_to(DOCS).as_posix() for p in DOCS.rglob("*.md")}
    unlisted = sources ^ {page for page, _ in PAGES}
    if unlisted:
        print(f"NAV and docs/ disagree on: {', '.join(sorted(unlisted))}")
        return 1

    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    version = pyproject["project"]["version"]
    if OUT.exists():
        shutil.rmtree(OUT)
    for source, _ in PAGES:
        target = OUT / out_name(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render_page(source, version), encoding="utf-8")
    shutil.copytree(
        DOCS / "images",
        OUT / "images",
        ignore=shutil.ignore_patterns("*.mp4", "*.png"),
    )

    errors = check_links((ROOT / "site").resolve())
    for error in errors:
        print(error)
    if not errors:
        print(f"Built {len(PAGES)} pages in site/docs/ with no broken links.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
