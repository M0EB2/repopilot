from app.search import search


def test_definitions_come_before_mentions(tmp_path):
    (tmp_path / "a.py").write_text("# save the user\ndef save_all():\n    pass\n\ndef save():\n    pass\n")
    results = search(tmp_path, [{"path": "a.py"}], "SAVE")
    assert [(r["kind"], r["line"]) for r in results] == [("function", 5), ("function", 2), ("text", 1)]
    assert search(tmp_path, [{"path": "a.py"}], "save")[0]["line"] == 5  # exact name wins
    assert search(tmp_path, [{"path": "a.py"}], "  ") == []
