import pytest

from app.ingest import index_files, parse_github_url


def test_parse_url():
    assert parse_github_url("https://github.com/a/b.git") == ("a", "b")
    for bad in ["file:///etc/passwd", "https://evil.com/a/b", "https://github.com/a/.."]:
        with pytest.raises(ValueError):
            parse_github_url(bad)


def test_index_skips_binary_and_vendor(tmp_path):
    (tmp_path / "A.java").write_text("class A {}\n")
    (tmp_path / "img.bin").write_bytes(b"\0\1")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "x.js").write_text("x")
    assert [f["path"] for f in index_files(tmp_path)] == ["A.java"]


def test_index_skips_symlinks(tmp_path):
    target = tmp_path / "A.java"
    target.write_text("class A {}\n")
    try:
        (tmp_path / "link").symlink_to(target)
    except OSError:
        pytest.skip("this account can't create symlinks")
    assert [f["path"] for f in index_files(tmp_path)] == ["A.java"]


def test_failed_update_keeps_the_old_copy(monkeypatch):
    import subprocess

    from app import ingest

    old = ingest.DATA_DIR / "repos" / "o__r"
    old.mkdir(parents=True)
    (old / "keep.txt").write_text("x")

    def fail(*args, **kwargs):
        raise subprocess.CalledProcessError(1, "git")

    monkeypatch.setattr(ingest.subprocess, "run", fail)
    with pytest.raises(subprocess.CalledProcessError):
        ingest.clone("https://github.com/o/r")
    assert (old / "keep.txt").exists() and not (old.parent / "o__r.new").exists()
