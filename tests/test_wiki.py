"""La wiki si genera dai README: nessuna sezione mancante, nessun link rotto."""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import build_wiki


def _anchors(md: str) -> set[str]:
    out, fence = set(), False
    for line in md.split("\n"):
        if line.startswith("```"):
            fence = not fence
        if not fence and (m := re.match(r"^#{1,6} (.+)$", line)):
            out.add(build_wiki.slug(m.group(1)))
    return out


def test_wiki_builds_without_broken_links(tmp_path: Path) -> None:
    build_wiki.build(tmp_path)
    pages = {p.stem: p.read_text(encoding="utf-8") for p in tmp_path.glob("*.md")}
    names = [page for lang in build_wiki.PAGES.values() for page, _t, _p in lang]
    assert len(names) == len(set(names)), "due pagine con lo stesso nome"
    assert {"Home", "_Sidebar", "_Footer", *names} <= set(pages)
    broken = []
    for name, md in pages.items():
        assert "{" not in re.sub(r"```.*?```|`[^`]*`|\{\{.*?\}\}|\{%.*?%\}", "", md, flags=re.DOTALL), name
        for target in re.findall(r"\]\(([^)\s]*)\)", md):
            if target.startswith(("http", "mailto")):
                continue
            page, _, anchor = target.partition("#")
            page = page or name
            if page not in pages or (anchor and anchor not in _anchors(pages[page])):
                broken.append((name, target))
    assert not broken, broken
