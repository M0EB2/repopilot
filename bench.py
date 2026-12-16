"""Plant known bugs in a throwaway copy and measure how often the agent fixes them."""
import argparse
import json
import os
import shutil
import tempfile
import time
from pathlib import Path

from app import debug, ingest, sandbox


PROJECTS = Path(__file__).parent / "benchmarks" / "projects"


def run_task(task: dict, provider: str, model: str, key: str) -> dict:
    source = PROJECTS / task["project"]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        root = Path(temp) / f"bench-{task['project']}"  # a fixed name reuses the download cache
        shutil.copytree(source, root, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        target = root / task["file"]
        text = target.read_text(encoding="utf-8")
        if text.count(task["find"]) != 1:
            return {"status": "invalid", "why": "code to break not found"}
        target.write_text(text.replace(task["find"], task["replace"]), encoding="utf-8")
        before = sandbox.run_tests(root)
        if before["stage"] == "setup":
            return {"status": "invalid", "why": "setup failed"}
        if before["passed"]:
            return {"status": "invalid", "why": "no test catches this bug"}
        start = time.time()
        result = debug.investigate(root, ingest.index_files(root), task["bug"], provider, model, key)
        return {"status": "fixed" if result["fixed"] else "not fixed",
                "attempts": len(result["attempts"]), "seconds": round(time.time() - start),
                "review": result.get("review", {}).get("approved"), "diff": result["diff"],
                "log": result["attempts"]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", default="openrouter")
    parser.add_argument("--model", required=True)
    parser.add_argument("--tasks", default=str(PROJECTS.parent / "tasks.json"))
    parser.add_argument("--resume", action="store_true", help="skip tasks already scored for this model")
    args = parser.parse_args()
    key = os.getenv("AI_API_KEY", "")
    saved = ingest.DATA_DIR / "benchmark_results.json"
    results = []
    if args.resume and saved.is_file():
        results = [r for r in json.loads(saved.read_text())
                   if r["model"] == args.model and r["status"] in ("fixed", "not fixed")]
    done = {r["id"] for r in results}
    for task in json.loads(Path(args.tasks).read_text(encoding="utf-8")):
        if task["id"] in done:
            continue
        try:
            outcome = run_task(task, args.provider, args.model, key)
        except (RuntimeError, OSError) as error:
            outcome = {"status": "error", "why": str(error)}
        results.append({"id": task["id"], "model": args.model, **outcome})
        print(task["id"], outcome["status"], outcome.get("attempts", ""), outcome.get("why", ""), flush=True)
        ingest.DATA_DIR.mkdir(parents=True, exist_ok=True)
        (ingest.DATA_DIR / "benchmark_results.json").write_text(json.dumps(results, indent=2))
    scored = [r for r in results if r["status"] in ("fixed", "not fixed")]
    print(f"Fixed {sum(r['status'] == 'fixed' for r in scored)} of {len(scored)} valid tasks")


if __name__ == "__main__":
    main()
