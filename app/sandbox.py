"""Run a repository's tests inside a locked-down Docker container."""
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path

from . import ingest

# (file that identifies the project, image, fetch dependencies, run tests)
MVN = "mvn -B -q -Dmaven.repo.local=/deps/m2"
PROJECTS = [
    ("pom.xml", "maven:3.9-eclipse-temurin-21",
     f"{MVN} clean test -Dgroups=repopilot-none -DfailIfNoTests=false",
     f"{MVN} -o clean test"),
    ("requirements.txt", "python:3.13-slim",
     "pip install -q --target /deps/python -r requirements.txt pytest",
     "PYTHONPATH=/deps/python:/work python -m pytest -q"),
]


def detect(root: Path):
    for marker, image, setup, test in PROJECTS:
        if (root / marker).is_file():
            return image, setup, test
    raise RuntimeError("Only Maven (pom.xml) and Python (requirements.txt) projects work so far.")


def docker(work: Path, image: str, command: str, network: bool, timeout: int):
    name = f"repopilot-{uuid.uuid4().hex[:12]}"
    args = ["docker", "run", "--rm", "--name", name,
            "--memory", "2g", "--cpus", "2", "--pids-limit", "512",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "-v", f"{work}:/work", "-w", "/work",
            # Downloads live outside the project, so its own checks never scan them.
            "-v", f"{work.parent / 'deps'}:/deps"]
    if not network:
        args += ["--network", "none"]
    try:
        return subprocess.run(args + [image, "sh", "-c", command], capture_output=True,
                              encoding="utf-8", errors="replace", timeout=timeout)
    except FileNotFoundError:
        raise RuntimeError("Docker isn't installed or isn't on your PATH.")
    except subprocess.TimeoutExpired:
        # Stopping the command line doesn't stop the container.
        subprocess.run(["docker", "rm", "-f", name], capture_output=True)
        raise RuntimeError("The run took too long and was stopped.")


class Sandbox:
    """A throwaway copy of a repo. Dependencies are fetched once, then tests run offline."""

    def __init__(self, root: Path):
        self.root = root
        self.image, self.setup, self.command = detect(root)

    def __enter__(self):
        self.temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.work = Path(self.temp.name) / "repo"
        # Work on a copy, so tests can't change the indexed files.
        shutil.copytree(self.root, self.work, ignore=shutil.ignore_patterns(".git", ".env*"), symlinks=True)
        # Each run gets its own copy of the cached downloads, so tests can't alter the cache.
        self.deps = Path(self.temp.name) / "deps"
        self.cache = ingest.DATA_DIR / "cache" / self.root.name
        if self.cache.is_dir():
            shutil.copytree(self.cache, self.deps)
        else:
            self.deps.mkdir()
        return self

    def __exit__(self, *error):
        self.temp.cleanup()

    def run(self, command: str, network: bool) -> dict:
        result = docker(self.work, self.image, command, network=network, timeout=900)
        return {"passed": result.returncode == 0, "output": (result.stdout + result.stderr)[-8000:]}

    def prepare(self) -> dict:
        # Runs on the original code only: proposed changes never get network access.
        result = self.run(self.setup, network=True)
        if result["passed"]:  # save before any proposed change has run
            shutil.copytree(self.deps, self.cache, dirs_exist_ok=True)
        return result

    def test(self, changed: dict[str, str] | None = None) -> dict:
        changed = changed or {}
        originals = {p: (self.work / p).read_bytes() for p in changed}
        for path, text in changed.items():
            (self.work / path).write_text(text, encoding="utf-8")
        try:
            return self.run(self.command, network=False)
        finally:
            for path, data in originals.items():
                (self.work / path).write_bytes(data)


def run_tests(root: Path) -> dict:
    with Sandbox(root) as box:
        ready = box.prepare()
        if not ready["passed"]:
            return {**ready, "stage": "setup"}
        return {**box.test(), "stage": "tests"}
