import subprocess

from app import sandbox


def test_tests_run_without_network(tmp_path, monkeypatch):
    (tmp_path / "requirements.txt").write_text("")
    calls = []

    def fake(args, **kwargs):
        calls.append(args)
        return subprocess.CompletedProcess(args, 0, "ok", "")

    monkeypatch.setattr(sandbox.subprocess, "run", fake)
    assert sandbox.run_tests(tmp_path)["passed"]
    assert "none" not in calls[0] and "none" in calls[1]


def test_dependencies_stay_outside_the_project():
    for _, _, setup, test in sandbox.PROJECTS:
        assert "/deps/" in setup and "/work/." not in setup + test


def test_deps_folder_is_mounted(tmp_path, monkeypatch):
    (tmp_path / "requirements.txt").write_text("")
    calls = []
    monkeypatch.setattr(sandbox.subprocess, "run",
                        lambda args, **k: calls.append(args) or subprocess.CompletedProcess(args, 0, "", ""))
    sandbox.run_tests(tmp_path)
    assert all(any(a.endswith(":/deps") for a in c) for c in calls)
