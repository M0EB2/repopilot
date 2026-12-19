import json

import pytest
from fastapi.testclient import TestClient

from app import history, ingest, main

client = TestClient(main.app)
RID = "o__r"


@pytest.fixture
def repo():
    root = ingest.DATA_DIR / "repos" / RID
    root.mkdir(parents=True)
    (root / "a.py").write_text("def add(a, b):\n    return a + b\n")
    (ingest.DATA_DIR / "indexes").mkdir(parents=True)
    (ingest.DATA_DIR / "indexes" / f"{RID}.json").write_text(
        json.dumps([{"path": "a.py", "language": "python", "lines": 2, "size": 30}]))
    return root


def test_list_includes_summary(repo):
    item = client.get("/repos").json()[0]
    assert item["id"] == RID and item["notes"] == 0 and item["updated"]


def test_delete_removes_everything_and_rejects_unknown_ids(repo):
    client.post(f"/repos/{RID}/notes", json={"notes": ["n"]})
    history.record(RID, "bug", "m", {"fixed": False, "diff": "", "attempts": []})
    history.record_ask(RID, "q", "m", "a", [])
    assert client.post(f"/repos/{RID}/delete", json={}).status_code == 200
    assert client.get("/repos").json() == []
    for sub in ("repos", "memory", "history"):
        assert not any((ingest.DATA_DIR / sub).glob("o__r*"))
    assert not history.asks_path(RID).exists()
    assert client.post("/repos/..%2Fdata/delete", json={}).status_code == 404


def test_overview_and_asks(repo):
    history.record(RID, "bug", "m", {"fixed": True, "diff": "d", "attempts": []})
    history.record_ask(RID, "q", "m", "a", [{"path": "a.py", "start": 1, "end": 2}])
    data = client.get("/overview").json()
    assert data["repos"] == 1 and data["investigations"] == {
        "total": 1, "fixed": 1, "recent": data["investigations"]["recent"]}
    assert data["benchmark"] is None
    assert client.get(f"/repos/{RID}/asks").json()[0]["question"] == "q"


def test_connection_test(monkeypatch):
    monkeypatch.setattr(main.ask, "complete", lambda *a: "OK")
    assert client.post("/ai/test", json={"provider": "openai", "model": "m"}).json()["ok"]
    assert client.post("/ai/test", json={"provider": "evil", "model": "m"}).status_code == 400
