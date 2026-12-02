#!/usr/bin/env python3
"""Refuse a push when a text of the local overrides appears in the repository.

Usage: check_local_texts.py <folder with the local texte.yaml / ersetzungen.yaml / menue.yaml> [repo root]

Only the *values* of the local files count (what is shown instead of the neutral default), plus the names of
the menu entries. The texts themselves are never printed: a hit is reported as file, line and key.
Exit code 1 if anything was found.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import yaml

MIN_LEN = 4


def _values(d, prefix=""):
    if isinstance(d, dict):
        for k, v in d.items():
            if k == "version":
                continue
            yield from _values(v, f"{prefix}{k}.")
    elif isinstance(d, list):
        for i, v in enumerate(d):
            yield from _values(v, f"{prefix}{i}.")
    elif isinstance(d, str):
        yield prefix.rstrip("."), d


def _load(path: Path):
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except FileNotFoundError:
        return {}


def local_texts(folder: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for key, val in _values(_load(folder / "texte.yaml")):
        out[f"texte:{key}"] = val
    rep = _load(folder / "ersetzungen.yaml")
    for section in ("felder", "werte", "kategorien", "eintraege"):
        for k, v in (rep.get(section) or {}).items():
            out[f"ersetzungen:{section}.{k}"] = str(v)
    for i, e in enumerate((_load(folder / "menue.yaml").get("eintraege") or [])):
        if isinstance(e, dict) and e.get("name"):
            out[f"menue:eintraege.{i}.name"] = str(e["name"])
    return out


def words(text: str) -> set[str]:
    """Whole text plus its words of at least MIN_LEN letters (placeholders and markup removed)."""
    text = re.sub(r"\{[^}]*\}|<[^>]+>", " ", text)
    ws = {w for w in re.findall(r"[\wÄÖÜäöüß]+", text) if len(w) >= MIN_LEN and not w.isdigit()}
    whole = text.strip()
    return ws | ({whole} if len(whole) >= MIN_LEN else set())


def main() -> int:
    folder = Path(sys.argv[1])
    root = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parent.parent
    files = subprocess.run(["git", "-C", str(root), "ls-files", "-co", "--exclude-standard"], check=True,
                           capture_output=True, text=True).stdout.split()
    repo = {f: (root / f).read_text(encoding="utf-8", errors="ignore") for f in files if (root / f).is_file()}
    neutral = " ".join(repo.get(f, "") for f in files if f.endswith("data/texte.yaml"))
    allowed_file = Path(__file__).with_name("neutral_words.txt")
    allowed = {w.strip().lower() for w in allowed_file.read_text(encoding="utf-8").splitlines()
               if w.strip() and not w.startswith("#")} if allowed_file.exists() else set()
    hits = 0
    for key, val in local_texts(folder).items():
        for w in words(val):
            if w.lower() in allowed:
                continue
            if re.search(rf"(?<![\wÄÖÜäöüß]){re.escape(w)}(?![\wÄÖÜäöüß])", neutral, re.I):
                continue  # also a neutral default (e.g. "Model")
            rx = re.compile(rf"(?<![\wÄÖÜäöüß]){re.escape(w)}(?![\wÄÖÜäöüß])", re.I)
            for f, text in repo.items():
                for n, line in enumerate(text.splitlines(), 1):
                    if rx.search(line):
                        print(f"{f}:{n}: Text aus {key}")
                        hits += 1
    print(f"{hits} Treffer" if hits else "Keine lokalen Texte im Repository.")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
