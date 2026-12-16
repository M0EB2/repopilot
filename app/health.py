"""Quick static checks. No AI, and none of the repository's code is run."""
import re
from pathlib import Path

from . import symbols

SOURCE = {"java", "python", "javascript", "typescript"}
TODO = re.compile(r"(#|//|/\*|^\s*\*).*\b(TODO|FIXME)\b")
TEST_NAME = re.compile(r"(^test_|_test$|Tests?$|\.test$|\.spec$)")
LONG_LINES = 60


def is_test(path: str) -> bool:
    p = Path(path)
    return bool({"test", "tests", "__tests__"} & set(p.parts)) or bool(TEST_NAME.search(p.stem))


def report(root: Path, files: list[dict]) -> list[dict]:
    findings = []

    def add(severity, kind, path, line, detail):
        findings.append({"severity": severity, "kind": kind, "path": path, "line": line, "detail": detail})

    source = [f for f in files if f["language"] in SOURCE]
    tested = {TEST_NAME.sub("", Path(f["path"]).stem) for f in source if is_test(f["path"])}
    for f in source:
        path = f["path"]
        data = (root / path).read_bytes()
        for number, line in enumerate(data.decode("utf-8", errors="replace").split("\n"), 1):
            if TODO.search(line):
                add("low", "Unfinished work", path, number, line.strip()[:200])
        if is_test(path):
            continue
        found = symbols.extract(path, data)
        for s in found:
            length = s["end"] - s["start"] + 1
            if s["kind"] in {"function", "method", "constructor"} and length > LONG_LINES:
                add("medium", "Long function", path, s["start"], f"{s['name']} is {length} lines")
        has_code = any(s["kind"] in {"function", "method"} for s in found)
        if has_code and Path(path).stem not in tested:
            add("medium", "No matching test file", path, 1, "No test file is named after this one")
    for f in files:
        if Path(f["path"]).name == "requirements.txt":
            text = (root / f["path"]).read_text(encoding="utf-8", errors="replace")
            for number, line in enumerate(text.split("\n"), 1):
                spec = line.split("#")[0].strip()
                if spec and not spec.startswith("-") and "==" not in spec:
                    add("low", "Unpinned dependency", f["path"], number, spec)
    return sorted(findings, key=lambda x: (x["severity"] != "medium", x["path"], x["line"]))
