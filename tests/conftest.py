import pytest

from app import ingest


@pytest.fixture(autouse=True)
def temp_data_dir(tmp_path_factory, monkeypatch):
    # Tests must never touch your real repositories or cache.
    monkeypatch.setattr(ingest, "DATA_DIR", tmp_path_factory.mktemp("data"))
