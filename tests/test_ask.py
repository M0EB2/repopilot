from app.ask import build_context


def test_picks_relevant_code_and_skips_env(tmp_path):
    (tmp_path / "auth.py").write_text("def login(user):\n    return user\n")
    (tmp_path / "other.py").write_text("def add():\n    pass\n")
    (tmp_path / ".env").write_text("LOGIN_SECRET=abc\n")
    files = [{"path": p} for p in ("auth.py", "other.py", ".env")]
    text, sources = build_context(tmp_path, files, "How does login work?")
    assert [s["path"] for s in sources] == ["auth.py"]
    assert "1: def login" in text and "SECRET" not in text


def test_finds_code_by_meaning_of_its_name_and_prefers_rare_words(tmp_path):
    (tmp_path / "a.java").write_text(
        "class A {\n  Owner findOwnerById(int id) { return null; }\n}\n")
    (tmp_path / "b.java").write_text("class B {\n  void owner() {}\n  void owner2() {}\n}\n")
    (tmp_path / "c.java").write_text("class C {\n  void render() {}\n}\n")
    files = [{"path": p} for p in ("a.java", "b.java", "c.java")]
    _, sources = build_context(tmp_path, files, "Where is an owner looked up by id?")
    assert sources[0]["path"] == "a.java" and "c.java" not in [s["path"] for s in sources]
