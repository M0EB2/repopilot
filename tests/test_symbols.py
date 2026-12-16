from app.symbols import extract


def names(path, code):
    return [(s["kind"], s["name"], s["start"]) for s in extract(path, code)]


def test_java():
    assert names("A.java", b"class A {\n  void run() {}\n}\n") == [("class", "A", 1), ("method", "run", 2)]


def test_python_and_tsx():
    assert names("a.py", b"def go():\n    pass\n") == [("function", "go", 1)]
    assert names("a.tsx", b"const App = () => <div />;\n") == [("function", "App", 1)]


def test_unsupported_file():
    assert extract("README.md", b"# hi") == []
