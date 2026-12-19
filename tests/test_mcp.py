import pytest

from app import mcp_server


def test_test_running_is_off_by_default(monkeypatch):
    monkeypatch.delenv("REPOPILOT_MCP_ALLOW_TESTS", raising=False)
    with pytest.raises(PermissionError):
        mcp_server.run_test_suite("anything")
