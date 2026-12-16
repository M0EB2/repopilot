import base64

import pytest

from app import github, pulls


def fake(remote_text, calls):
    def api(url, body=None, method=None):
        calls.append((url, body, method))
        if url.endswith("/o/r"):
            return {"permissions": {"push": True}, "default_branch": "main"}
        if "/git/ref/" in url:
            return {"object": {"sha": "h"}}
        if "?ref=" in url:
            return {"content": base64.b64encode(remote_text).decode(), "sha": "s"}
        return {"html_url": "pr"}
    return api


def test_opens_pull_request_on_a_new_branch(monkeypatch):
    calls = []
    monkeypatch.setitem(github.session, "token", "t")
    monkeypatch.setattr(pulls, "api", fake(b"a\r\n", calls))
    assert pulls.open_pull_request("o__r", {"a.py": "a\n"}, {"a.py": "b\n"}, "Fix") == "pr"
    sent = next(body for _, body, method in calls if method == "PUT")
    assert sent["branch"].startswith("repopilot/") and base64.b64decode(sent["content"]) == b"b\r\n"


def test_refuses_when_github_differs(monkeypatch):
    calls = []
    monkeypatch.setitem(github.session, "token", "t")
    monkeypatch.setattr(pulls, "api", fake(b"other\n", calls))
    with pytest.raises(RuntimeError):
        pulls.open_pull_request("o__r", {"a.py": "a\n"}, {"a.py": "b\n"}, "Fix")
    assert all(body is None for _, body, _ in calls)  # nothing was written
