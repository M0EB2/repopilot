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
