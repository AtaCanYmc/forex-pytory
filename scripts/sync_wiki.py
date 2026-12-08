import argparse
import shutil
from pathlib import Path

_DOC_MAP = {
    "docs/index.md": "Home.md",
    "docs/usage/cli.md": "CLI-Reference.md",
    "docs/usage/library.md": "Python-SDK.md",
    "docs/usage/mcp.md": "MCP-Integration.md",
    "docs/intelligence.md": "Economic-Intelligence.md",
    "docs/operations.md": "Operations.md",
}

_SIDEBAR = """### forex-pytory

- [[Home]]
- [[CLI Reference|CLI-Reference]]
- [[Python SDK|Python-SDK]]
- [[Economic Intelligence|Economic-Intelligence]]
- [[Operations|Operations]]
- [[MCP Integration|MCP-Integration]]

---

### Links

- [Website](https://atacanymc.com.tr/forex-pytory/)
- [Repository](https://github.com/AtaCanYmc/forex-pytory)
- [Roadmap](https://github.com/AtaCanYmc/forex-pytory/blob/main/ROADMAP.md)
"""

_FOOTER = (
    "---\n"
    "`forex-pytory` · Licensed under "
    "[Apache-2.0](https://github.com/AtaCanYmc/forex-pytory/blob/main/LICENSE) · "
    "[Report an Issue](https://github.com/AtaCanYmc/forex-pytory/issues)\n"
)


def sync_wiki(repo_root: Path, wiki_dir: Path) -> list[str]:
    """Generate Wiki-ready Markdown files from authoritative docs/."""
    wiki_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    for src_rel, dst_name in _DOC_MAP.items():
        src = repo_root / src_rel
        if src.exists():
            shutil.copyfile(src, wiki_dir / dst_name)
            written.append(dst_name)
    (wiki_dir / "_Sidebar.md").write_text(_SIDEBAR, encoding="utf-8")
    (wiki_dir / "_Footer.md").write_text(_FOOTER, encoding="utf-8")
    written.extend(["_Sidebar.md", "_Footer.md"])
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync docs/ to GitHub Wiki.")
    parser.add_argument("--wiki-dir", type=Path, required=True)
    args = parser.parse_args()
    written = sync_wiki(Path(__file__).resolve().parent.parent, args.wiki_dir)
    print(f"Synced {len(written)} wiki files: {', '.join(written)}")


if __name__ == "__main__":
    main()
