from app.ask import build_context


def test_picks_relevant_code_and_skips_env(tmp_path):
    (tmp_path / "auth.py").write_text("def login(user):\n    return user\n")
    (tmp_path / "other.py").write_text("def add():\n    pass\n")
    (tmp_path / ".env").write_text("LOGIN_SECRET=abc\n")
    files = [{"path": p} for p in ("auth.py", "other.py", ".env")]
    text, sources = build_context(tmp_path, files, "How does login work?")
    assert [s["path"] for s in sources] == ["auth.py"]
    assert "1: def login" in text and "SECRET" not in text
