"""Clone a public GitHub repo and index its text files."""
import os
import re
import shutil
import stat
import subprocess
from pathlib import Path

DATA_DIR = Path(os.getenv("REPOPILOT_DATA") or Path(__file__).resolve().parents[1] / "data")
MAX_FILE_BYTES = 500_000
SKIP_DIRS = {".git", "node_modules", "target", "build", "dist", ".venv", "__pycache__", ".next"}
LANGUAGES = {
    ".java": "java", ".py": "python", ".js": "javascript", ".jsx": "javascript",
    ".ts": "typescript", ".tsx": "typescript", ".md": "markdown", ".xml": "xml",
    ".json": "json", ".yml": "yaml", ".yaml": "yaml", ".sql": "sql",
    ".properties": "properties", ".gradle": "gradle", ".html": "html", ".css": "css",
}
GITHUB_URL = re.compile(r"^https://github\.com/([A-Za-z0-9-]+)/([A-Za-z0-9._-]+?)(?:\.git)?/?$")


def parse_github_url(url: str) -> tuple[str, str]:
    match = GITHUB_URL.match(url.strip())
    if not match or match.group(2) in {".", ".."}:
        raise ValueError("Expected a URL like https://github.com/owner/repo")
    return match.group(1), match.group(2)


def remove_readonly(func, path, _):
    os.chmod(path, stat.S_IWRITE)
    func(path)


def clone(url: str) -> tuple[str, Path]:
    owner, name = parse_github_url(url)
    repo_id = f"{owner}__{name}"
    dest = DATA_DIR / "repos" / repo_id
    fresh = dest.parent / f"{repo_id}.new"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if fresh.exists():
        shutil.rmtree(fresh, onexc=remove_readonly)
    try:
        subprocess.run(
            ["git", "-c", "core.symlinks=false", "clone", "--depth", "50",
             f"https://github.com/{owner}/{name}.git", str(fresh)],
            check=True, capture_output=True, text=True, timeout=120,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
        )
    except BaseException:
        shutil.rmtree(fresh, ignore_errors=True)
        raise
    if dest.exists():
        shutil.rmtree(dest, onexc=remove_readonly)
    fresh.rename(dest)
    return repo_id, dest


def index_files(root: Path) -> list[dict]:
    files = []
    for folder, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in names:
            path = Path(folder) / name
            # Never follow symlinks: a repo could point one at your own files.
            if path.is_symlink() or path.stat().st_size > MAX_FILE_BYTES:
                continue
            data = path.read_bytes()
            if b"\0" in data:  # binary
                continue
            files.append({
                "path": path.relative_to(root).as_posix(),
                "language": LANGUAGES.get(path.suffix.lower(), "other"),
                "lines": len(data.splitlines()),
                "size": len(data),
            })
    return sorted(files, key=lambda f: f["path"])
