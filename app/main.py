import json
import shutil
import subprocess
import uuid
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, SecretStr

from . import ask, debug, github, health, history, ingest, memory, pulls, sandbox, search, symbols

app = FastAPI(title="RepoPilot")


class RepoRequest(BaseModel):
    url: str


def load_index(repo_id: str) -> list[dict]:
    index_dir = ingest.DATA_DIR / "indexes"
    # Look the id up among real index files so it can't be used to escape the folder.
    for path in index_dir.glob("*.json"):
        if path.stem == repo_id:
            return json.loads(path.read_text())
    raise HTTPException(404, "Repository not found")


def clone_and_index(url: str) -> dict:
    try:
        repo_id, root = ingest.clone(url)
    except ValueError as error:
        raise HTTPException(400, str(error))
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        raise HTTPException(502, "Clone failed. Is the repository public?")
    files = ingest.index_files(root)
    index_dir = ingest.DATA_DIR / "indexes"
    index_dir.mkdir(parents=True, exist_ok=True)
    (index_dir / f"{repo_id}.json").write_text(json.dumps(files))
    return {"id": repo_id, "files": len(files), "lines": sum(f["lines"] for f in files)}


@app.post("/repos")
def add_repo(request: RepoRequest):
    return clone_and_index(request.url)


class Empty(BaseModel):  # a JSON body stops other websites from posting here
    pass


@app.post("/repos/{repo_id}/update")
def update_repo(repo_id: str, _: Empty):
    load_index(repo_id)
    return clone_and_index(f"https://github.com/{repo_id.replace('__', '/', 1)}")


@app.post("/repos/{repo_id}/delete")
def delete_repo(repo_id: str, _: Empty):
    load_index(repo_id)  # only ids that exist can be deleted
    data = ingest.DATA_DIR
    if (data / "repos" / repo_id).exists():
        shutil.rmtree(data / "repos" / repo_id, onexc=ingest.remove_readonly)
    shutil.rmtree(data / "cache" / repo_id, ignore_errors=True)
    for path in (data / "indexes" / f"{repo_id}.json", data / "memory" / f"{repo_id}.json",
                 data / "history" / f"{repo_id}.json", data / "history" / "asks" / f"{repo_id}.json"):
        path.unlink(missing_ok=True)
    return {}


@app.get("/repos/{repo_id}/files")
def list_files(repo_id: str):
    return load_index(repo_id)


@app.get("/repos/{repo_id}/file")
def read_file(repo_id: str, path: str):
    # Only paths that were indexed can be read.
    if path not in {f["path"] for f in load_index(repo_id)}:
        raise HTTPException(404, "File not found")
    full = ingest.DATA_DIR / "repos" / repo_id / path
    return {"path": path, "content": full.read_text(encoding="utf-8", errors="replace")}


@app.get("/repos")
def list_repos():
    repos = []
    for path in sorted((ingest.DATA_DIR / "indexes").glob("*.json")):
        files = json.loads(path.read_text())
        languages: dict[str, int] = {}
        for f in files:
            languages[f["language"]] = languages.get(f["language"], 0) + f["lines"]
        repos.append({"id": path.stem, "files": len(files), "lines": sum(languages.values()),
                      "languages": languages, "notes": len(memory.load(path.stem)),
                      "investigations": len(history.load(path.stem)),
                      "updated": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(timespec="seconds")})
    return repos


@app.get("/repos/{repo_id}/symbols")
def list_symbols(repo_id: str, path: str | None = None):
    found = []
    for f in load_index(repo_id):
        if path is None or f["path"] == path:
            data = (ingest.DATA_DIR / "repos" / repo_id / f["path"]).read_bytes()
            found += [{**s, "path": f["path"]} for s in symbols.extract(f["path"], data)]
    return found


@app.get("/repos/{repo_id}/search")
def search_repo(repo_id: str, q: str):
    files = load_index(repo_id)
    return search.search(ingest.DATA_DIR / "repos" / repo_id, files, q)


class AskRequest(BaseModel):
    question: str
    provider: str
    model: str
    api_key: SecretStr = SecretStr("")


@app.post("/repos/{repo_id}/ask")
def ask_repo(repo_id: str, request: AskRequest):
    if request.provider not in ask.PROVIDERS:
        raise HTTPException(400, "Unknown AI provider")
    files = load_index(repo_id)
    budget = 8_000 if request.provider == "ollama" else 24_000
    context, sources = ask.build_context(ingest.DATA_DIR / "repos" / repo_id, files, request.question, budget)
    if not sources:
        raise HTTPException(400, "No matching code. Use a class, function or file name in your question.")
    messages = [{"role": "system", "content": ask.SYSTEM},
                {"role": "user", "content": memory.as_prompt(repo_id) + f"Question: {request.question}\n\nExcerpts:{context}"}]
    try:
        answer = ask.complete(request.provider, request.model, request.api_key.get_secret_value(), messages)
    except RuntimeError as error:
        raise HTTPException(502, str(error))
    history.record_ask(repo_id, request.question, request.model, answer, sources)
    return {"answer": answer, "sources": sources}


def github_call(action):
    try:
        return action()
    except RuntimeError as error:
        raise HTTPException(400, str(error))
    except OSError:
        raise HTTPException(502, "Couldn't reach GitHub. Check your client ID and connection.")


@app.get("/github/me")
def github_me():
    s = github.session
    return {"login": s.get("login"), "name": s.get("name"), "avatar": s.get("avatar"), "url": s.get("url")}


@app.post("/github/start")
def github_start(_: Empty):
    return github_call(github.start)


@app.post("/github/poll")
def github_poll(_: Empty):
    return github_call(github.poll)


@app.post("/github/logout")
def github_logout(_: Empty):
    github.session.clear()
    return {}


@app.get("/github/repos")
def github_repos():
    return github_call(github.repos)


@app.post("/repos/{repo_id}/test")
def test_repo(repo_id: str, _: Empty):
    load_index(repo_id)  # rejects unknown ids
    try:
        return sandbox.run_tests(ingest.DATA_DIR / "repos" / repo_id)
    except RuntimeError as error:
        raise HTTPException(400, str(error))


class DebugRequest(BaseModel):
    bug: str
    provider: str
    model: str
    api_key: SecretStr = SecretStr("")


@app.post("/repos/{repo_id}/debug")
def debug_repo(repo_id: str, request: DebugRequest):
    if request.provider not in ask.PROVIDERS:
        raise HTTPException(400, "Unknown AI provider")
    files = load_index(repo_id)
    try:
        root = ingest.DATA_DIR / "repos" / repo_id
        result = debug.investigate(root, files, request.bug, request.provider, request.model,
                                   request.api_key.get_secret_value(), memory.as_prompt(repo_id))
        history.record(repo_id, request.bug, request.model, result)
        changed = result.pop("files", None)
        if changed:  # keep the tested fix here, so the browser can't swap in different code
            originals = {p: (root / p).read_text(encoding="utf-8") for p in changed}
            result["fix_id"] = uuid.uuid4().hex
            fixes[result["fix_id"]] = (repo_id, originals, changed)
        return result
    except RuntimeError as error:
        raise HTTPException(400, str(error))


fixes: dict = {}


class PullRequest(BaseModel):
    title: str


@app.get("/repos/{repo_id}/issues")
def repo_issues(repo_id: str):
    load_index(repo_id)
    return github_call(lambda: pulls.issues(repo_id))


@app.post("/fixes/{fix_id}/pull-request")
def create_pull_request(fix_id: str, request: PullRequest):
    if fix_id not in fixes:
        raise HTTPException(404, "That fix has expired. Run the investigation again.")
    url = github_call(lambda: pulls.open_pull_request(*fixes[fix_id], request.title))
    del fixes[fix_id]
    return {"url": url}


@app.get("/repos/{repo_id}/health")
def repo_health(repo_id: str):
    files = load_index(repo_id)
    return health.report(ingest.DATA_DIR / "repos" / repo_id, files)


class Notes(BaseModel):
    notes: list[str]


@app.get("/repos/{repo_id}/notes")
def get_notes(repo_id: str):
    load_index(repo_id)
    return memory.load(repo_id)


@app.post("/repos/{repo_id}/notes")
def set_notes(repo_id: str, request: Notes):
    load_index(repo_id)
    return memory.save(repo_id, request.notes)


@app.get("/repos/{repo_id}/history")
def repo_history(repo_id: str):
    load_index(repo_id)
    return list(reversed(history.load(repo_id)))


@app.get("/repos/{repo_id}/asks")
def repo_asks(repo_id: str):
    load_index(repo_id)
    return list(reversed(history.load_asks(repo_id)))


class AITest(BaseModel):
    provider: str
    model: str
    api_key: SecretStr = SecretStr("")


@app.post("/ai/test")
def test_ai(request: AITest):
    if request.provider not in ask.PROVIDERS:
        raise HTTPException(400, "Unknown AI provider")
    try:
        reply = ask.complete(request.provider, request.model, request.api_key.get_secret_value(),
                             [{"role": "user", "content": "Reply with the single word OK."}])
    except RuntimeError as error:
        raise HTTPException(502, str(error))
    return {"ok": True, "reply": reply[:100]}


@app.get("/overview")
def overview():
    repos = list_repos()
    languages: dict[str, int] = {}
    for r in repos:
        for name, lines in r["languages"].items():
            languages[name] = languages.get(name, 0) + lines
    runs = history.all_runs()
    benchmark = None
    saved = ingest.DATA_DIR / "benchmark_results.json"
    if saved.is_file():
        results = json.loads(saved.read_text(encoding="utf-8"))
        valid = [r for r in results if r["status"] in ("fixed", "not fixed")]
        if results:
            benchmark = {"model": results[-1]["model"], "total": len(results), "valid": len(valid),
                         "fixed": sum(r["status"] == "fixed" for r in valid)}
    return {"repos": len(repos), "files": sum(r["files"] for r in repos),
            "lines": sum(r["lines"] for r in repos), "languages": languages,
            "investigations": {"total": len(runs), "fixed": sum(r["fixed"] for r in runs),
                               "recent": [{k: r[k] for k in ("repo", "bug", "fixed", "time", "model")}
                                          for r in runs[:5]]},
            "benchmark": benchmark}
