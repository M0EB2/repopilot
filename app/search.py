"""Keyword and symbol-name search over indexed files."""
from pathlib import Path

from . import symbols


def search(root: Path, files: list[dict], query: str, limit: int = 50) -> list[dict]:
    needle = query.strip().lower()
    if not needle:
        return []
    definitions, mentions = [], []
    for f in files:
        data = (root / f["path"]).read_bytes()
        lines = data.decode("utf-8", errors="replace").split("\n")
        if needle not in "\n".join(lines).lower():
            continue
        seen = set()
        for s in symbols.extract(f["path"], data):
            if needle in s["name"].lower():
                seen.add(s["start"])
                definitions.append({"path": f["path"], "line": s["start"], "kind": s["kind"],
                                    "text": s["name"], "exact": s["name"].lower() == needle})
        for number, line in enumerate(lines, 1):
            if needle in line.lower() and number not in seen:
                mentions.append({"path": f["path"], "line": number, "kind": "text",
                                 "text": line.strip()[:200], "exact": False})
    definitions.sort(key=lambda d: not d["exact"])  # exact names first
    return (definitions + mentions)[:limit]
