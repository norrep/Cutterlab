#!/usr/bin/env python3
"""
Vérifie qu'aucun fichier Python dans core/ ne référence Streamlit.

Usage : python scripts/check_core_no_streamlit.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORE_DIR = ROOT / "core"

SUBSTRING_PATTERNS = (
    "import streamlit",
    "from streamlit",
)
# Appels Streamlit (st.button, st.session_state, …) — pas les sous-chaînes « request. » etc.
ST_DOT_PATTERN = re.compile(r"\bst\.")


def check_file(path: Path) -> list[tuple[int, str, str]]:
    """Retourne les occurrences (ligne, motif, contenu) trouvées dans un fichier."""
    hits: list[tuple[int, str, str]] = []
    text = path.read_text(encoding="utf-8")
    for line_no, line in enumerate(text.splitlines(), start=1):
        for pattern in SUBSTRING_PATTERNS:
            if pattern in line:
                hits.append((line_no, pattern, line.strip()))
        if ST_DOT_PATTERN.search(line):
            hits.append((line_no, "st.", line.strip()))
    return hits


def main() -> int:
    if not CORE_DIR.is_dir():
        print(f"ERREUR: dossier introuvable: {CORE_DIR}", file=sys.stderr)
        return 1

    py_files = sorted(CORE_DIR.rglob("*.py"))
    if not py_files:
        print(f"ERREUR: aucun fichier .py dans {CORE_DIR}", file=sys.stderr)
        return 1

    violations: list[tuple[Path, list[tuple[int, str, str]]]] = []
    for path in py_files:
        hits = check_file(path)
        if hits:
            violations.append((path, hits))

    if violations:
        print("Streamlit reference(s) found in core/:", file=sys.stderr)
        for path, hits in violations:
            rel = path.relative_to(ROOT)
            for line_no, pattern, content in hits:
                print(
                    f"  {rel}:{line_no} [{pattern!r}] {content}",
                    file=sys.stderr,
                )
        return 1

    print("OK — no Streamlit reference found in core/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
