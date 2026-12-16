"""Short notes about each repository, saved only when a person chooses to."""
import json

from . import ingest

MAX_NOTES = 20
MAX_CHARS = 500


def path_for(repo_id: str):
    return ingest.DATA_DIR / "memory" / f"{repo_id}.json"


def load(repo_id: str) -> list[str]:
    path = path_for(repo_id)
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []


def save(repo_id: str, notes: list[str]) -> list[str]:
    cleaned = [n.strip()[:MAX_CHARS] for n in notes if n.strip()][-MAX_NOTES:]
    path_for(repo_id).parent.mkdir(parents=True, exist_ok=True)
    path_for(repo_id).write_text(json.dumps(cleaned), encoding="utf-8")
    return cleaned


def as_prompt(repo_id: str) -> str:
    notes = load(repo_id)
    if not notes:
        return ""
    return "Saved notes about this repository (may be out of date; trust the code first):\n" + \
        "".join(f"- {n}\n" for n in notes) + "\n"
