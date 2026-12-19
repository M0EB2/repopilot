"""A saved record of each investigation. API keys are never stored."""
import json
import uuid
from datetime import datetime, timezone

from . import ingest

MAX_RUNS = 50


def path_for(repo_id: str):
    return ingest.DATA_DIR / "history" / f"{repo_id}.json"


def load(repo_id: str) -> list[dict]:
    path = path_for(repo_id)
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []


def record(repo_id: str, bug: str, model: str, result: dict) -> None:
    attempts = [{**a, "output": a.get("output", "")[-1500:]} for a in result["attempts"]]
    entry = {"id": uuid.uuid4().hex, "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "bug": bug[:2000], "model": model, "fixed": result["fixed"], "diff": result["diff"],
             "review": result.get("review"), "attempts": attempts}
    runs = (load(repo_id) + [entry])[-MAX_RUNS:]
    path_for(repo_id).parent.mkdir(parents=True, exist_ok=True)
    path_for(repo_id).write_text(json.dumps(runs), encoding="utf-8")


def all_runs() -> list[dict]:
    """Every saved investigation across repositories, newest first."""
    runs = []
    for path in (ingest.DATA_DIR / "history").glob("*.json"):
        runs += [{**r, "repo": path.stem} for r in json.loads(path.read_text(encoding="utf-8"))]
    return sorted(runs, key=lambda r: r["time"], reverse=True)


def asks_path(repo_id: str):
    return ingest.DATA_DIR / "history" / "asks" / f"{repo_id}.json"


def load_asks(repo_id: str) -> list[dict]:
    path = asks_path(repo_id)
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []


def record_ask(repo_id: str, question: str, model: str, answer: str, sources: list[dict]) -> None:
    entry = {"id": uuid.uuid4().hex, "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "question": question[:2000], "model": model, "answer": answer[:20000], "sources": sources[:30]}
    items = (load_asks(repo_id) + [entry])[-MAX_RUNS:]
    asks_path(repo_id).parent.mkdir(parents=True, exist_ok=True)
    asks_path(repo_id).write_text(json.dumps(items), encoding="utf-8")
