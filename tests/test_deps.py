from app.deps import list_dependencies


def test_reads_three_formats(tmp_path):
    (tmp_path / "requirements.txt").write_text("fastapi>=0.1  # web\n-r other.txt\nmcp==1.9\n")
    (tmp_path / "package.json").write_text('{"dependencies": {"react": "^19"}}')
    (tmp_path / "pom.xml").write_text(
        "<dependency><artifactId>junit</artifactId><version>5.1</version></dependency>"
        "<dependency><artifactId>spring-web</artifactId></dependency>")
    files = [{"path": p} for p in ("requirements.txt", "package.json", "pom.xml")]
    found = {d["name"]: d["version"] for d in list_dependencies(tmp_path, files)}
    assert found == {"fastapi": "fastapi>=0.1", "mcp": "mcp==1.9", "react": "^19",
                     "junit": "5.1", "spring-web": "managed elsewhere"}
