import json
import shutil
import subprocess
import sys

import pytest

import bench

TASKS = json.loads((bench.PROJECTS.parent / "tasks.json").read_text())


def passes(folder):
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"],
                          cwd=folder, capture_output=True).returncode == 0


@pytest.mark.parametrize("task", TASKS, ids=lambda t: t["id"])
def test_each_planted_bug_is_caught(task, tmp_path):
    root = tmp_path / "p"
    shutil.copytree(bench.PROJECTS / task["project"], root, ignore=shutil.ignore_patterns("__pycache__"))
    assert passes(root)
    target = root / task["file"]
    text = target.read_text()
    assert text.count(task["find"]) == 1
    target.write_text(text.replace(task["find"], task["replace"]))
    shutil.rmtree(root / "__pycache__", ignore_errors=True)
    assert not passes(root)
