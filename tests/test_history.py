from app import history


def test_records_newest_last_and_caps(tmp_path):
    result = {"fixed": True, "diff": "d", "attempts": [{"result": "ok", "output": "x" * 5000}]}
    for i in range(60):
        history.record("r", f"bug {i}", "m", result)
    runs = history.load("r")
    assert len(runs) == 50 and runs[-1]["bug"] == "bug 59"
    assert len(runs[0]["attempts"][0]["output"]) == 1500
    assert "key" not in str(runs[0]).lower()
