from app.health import report


def test_report(tmp_path):
    (tmp_path / "a.py").write_text("# TODO: finish\ndef a():\n    return 'TODO'\n")
    (tmp_path / "b.py").write_text("def b():\n    pass\n")
    (tmp_path / "test_b.py").write_text("def test_b():\n    pass\n")
    files = [{"path": p, "language": "python"} for p in ("a.py", "b.py", "test_b.py")]
    found = report(tmp_path, files)
    assert [(f["kind"], f["path"], f["line"]) for f in found] == [
        ("No matching test file", "a.py", 1), ("Unfinished work", "a.py", 1)]
