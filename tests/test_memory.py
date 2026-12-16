from app import memory


def test_notes_are_saved_trimmed_and_capped():
    assert memory.as_prompt("r") == ""
    saved = memory.save("r", ["  uses JWT ", "", "x" * 900])
    assert saved[0] == "uses JWT" and len(saved[1]) == 500
    assert "- uses JWT" in memory.as_prompt("r")
    assert len(memory.save("r", ["n"] * 30)) == 20
