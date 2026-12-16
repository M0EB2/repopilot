import json
import subprocess

from app import ask, debug, sandbox


def reply(path, old, new):
    return json.dumps({"explanation": "x", "edits": [{"path": path, "old": old, "new": new}]})


def test_retries_then_returns_diff_and_leaves_repo_alone(tmp_path, monkeypatch):
    (tmp_path / "requirements.txt").write_text("")
    (tmp_path / "calc.py").write_text("def add(a, b):\n    return a - b\n")
    replies = iter([reply("tests/test_calc.py", "a", "b"), reply("calc.py", "a - b", "a + b"),
                    '{"approved": true, "comments": "ok"}'])
    monkeypatch.setattr(ask, "complete", lambda *a: next(replies))
    monkeypatch.setattr(sandbox.subprocess, "run",
                        lambda args, **k: subprocess.CompletedProcess(args, 0, "", ""))
    result = debug.investigate(tmp_path, [{"path": "calc.py"}], "add is wrong", "openai", "m", "k")
    assert result["fixed"] and len(result["attempts"]) == 2 and result["review"]["approved"]
    assert "+    return a + b" in result["diff"]
    assert "a - b" in (tmp_path / "calc.py").read_text()


def test_protected_paths():
    assert debug.is_protected("src/test/java/A.java") and debug.is_protected("pom.xml")
    assert not debug.is_protected("src/main/java/Owner.java")


def test_matches_despite_different_indentation():
    text = "class A {\n\tvoid f() {\n\t\tif (x != null) {\n\t\t}\n\t}\n}\n"
    fixed = debug.replace(text, "    if (x != null) {", "    if (x == null) {", "A.java")
    assert fixed == text.replace("!=", "==")


def test_bad_review_reply_is_not_an_approval(monkeypatch):
    monkeypatch.setattr(ask, "complete", lambda *a: '{"approved": "yes"}')
    assert debug.review("b", "d", "openai", "m", "k")["approved"] is None


def test_feedback_includes_errors_and_failing_test_code(tmp_path):
    (tmp_path / "test").mkdir()
    (tmp_path / "test" / "CartTests.java").write_text(
        'class CartTests {\n\tvoid blankName() {\n\t\tsend("\\t \\n");\n\t}\n}\n')
    log = "SQL noise\n[ERROR]   CartTests.blankName No errors for field\nmore noise"
    text = debug.feedback(tmp_path, [{"path": "test/CartTests.java"}], log)
    assert "noise" not in text and "send(" in text
