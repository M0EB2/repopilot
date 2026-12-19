"""List declared dependencies. This reads files only; it doesn't check for vulnerabilities."""
import json
import re
from pathlib import Path


def list_dependencies(root: Path, files: list[dict]) -> list[dict]:
    found = []
    for f in files:
        name = Path(f["path"]).name
        text = (root / f["path"]).read_text(encoding="utf-8", errors="replace")
        if name == "requirements.txt":
            for line in text.split("\n"):
                spec = line.split("#")[0].strip()
                if spec and not spec.startswith("-"):
                    found.append({"file": f["path"], "name": re.split(r"[=<>~!\[; ]", spec)[0], "version": spec})
        elif name == "package.json":
            try:
                data = json.loads(text)
            except ValueError:
                continue
            for group in ("dependencies", "devDependencies"):
                for dep, version in (data.get(group) or {}).items():
                    found.append({"file": f["path"], "name": dep, "version": str(version)})
        elif name == "pom.xml":
            for block in re.findall(r"<dependency>(.*?)</dependency>", text, re.S):
                artifact = re.search(r"<artifactId>\s*([^<\s]+)\s*</artifactId>", block)
                version = re.search(r"<version>\s*([^<\s]+)\s*</version>", block)
                if artifact:
                    found.append({"file": f["path"], "name": artifact.group(1),
                                  "version": version.group(1) if version else "managed elsewhere"})
    return found
