"""Read issues, and open a pull request for a fix you approved."""
import base64
import json
import urllib.parse
import urllib.request
import uuid

from . import github

API = "https://api.github.com/repos"


def api(url: str, body: dict | None = None, method: str | None = None):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "RepoPilot"}
    if "token" in github.session:
        headers["Authorization"] = f"Bearer {github.session['token']}"
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data, headers, method=method)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def full_name(repo_id: str) -> str:
    return repo_id.replace("__", "/", 1)


def issues(repo_id: str) -> list[dict]:
    found = api(f"{API}/{full_name(repo_id)}/issues?state=open&per_page=30")
    return [{"number": i["number"], "title": i["title"], "body": (i.get("body") or "")[:4000]}
            for i in found if "pull_request" not in i]


def open_pull_request(repo_id: str, originals: dict[str, str], changed: dict[str, str], title: str) -> str:
    if "token" not in github.session:
        raise RuntimeError("Sign in with GitHub first.")
    repo = f"{API}/{full_name(repo_id)}"
    info = api(repo)
    if not info.get("permissions", {}).get("push"):
        raise RuntimeError("Pull requests only work on repositories you can push to.")
    base = info["default_branch"]
    head = api(f"{repo}/git/ref/heads/{urllib.parse.quote(base)}")["object"]["sha"]
    # Check every file before creating anything.
    updates = []
    for path, text in changed.items():
        url = f"{repo}/contents/{urllib.parse.quote(path)}"
        remote = api(f"{url}?ref={head}")
        current = base64.b64decode(remote["content"]).decode("utf-8")
        if current.replace("\r\n", "\n") != originals[path].replace("\r\n", "\n"):
            raise RuntimeError(f"{path} on GitHub differs from your copy. Re-add the repository.")
        if "\r\n" in current:
            text = text.replace("\r\n", "\n").replace("\n", "\r\n")
        updates.append((url, remote["sha"], base64.b64encode(text.encode()).decode()))
    branch = f"repopilot/fix-{uuid.uuid4().hex[:8]}"
    api(f"{repo}/git/refs", {"ref": f"refs/heads/{branch}", "sha": head})
    for url, sha, content in updates:
        api(url, {"message": title, "content": content, "sha": sha, "branch": branch}, "PUT")
    pull = api(f"{repo}/pulls", {"title": title, "head": branch, "base": base,
                                 "body": "Proposed by RepoPilot and approved by a person. Please review."})
    return pull["html_url"]
