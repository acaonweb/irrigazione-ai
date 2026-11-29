"""Note di una release prese da CHANGELOG.md.

Uso: python scripts/release_notes.py v0.16.3 [--exact]
Stampa la sezione della versione; se non c'è, la sezione [Unreleased]
(con --exact solo la sezione della versione). Esce con codice 1 se non trova nulla.
"""

from __future__ import annotations

from pathlib import Path
import re
import sys

CHANGELOG = Path(__file__).resolve().parent.parent / "CHANGELOG.md"
HEADING = re.compile(r"^## \[(?P<name>[^\]]+)\]", re.MULTILINE)


def sections(text: str) -> dict[str, str]:
    """Sezioni del changelog per nome ("0.16.3", "Unreleased")."""
    found = list(HEADING.finditer(text))
    result = {}
    for i, match in enumerate(found):
        start = text.index("\n", match.start()) + 1
        end = found[i + 1].start() if i + 1 < len(found) else len(text)
        result[match.group("name")] = text[start:end].strip()
    return result


def notes(tag: str, exact: bool = False) -> str | None:
    """Testo delle note per un tag (con o senza la v davanti)."""
    version = tag.strip().lstrip("vV").lstrip(".")
    parts = sections(CHANGELOG.read_text(encoding="utf-8"))
    if exact:
        return parts.get(version)
    return parts.get(version) or parts.get("Unreleased") or None


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--exact"]
    text = notes(args[0], "--exact" in sys.argv) if args else None
    if not text:
        sys.exit(1)
    print(text)
