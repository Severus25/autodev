import pytest

from autodev import storage
from autodev.config import settings
from autodev.state import initial_state


@pytest.fixture(autouse=True)
def tmp_paths(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "db_path", str(tmp_path / "db" / "t.db"))
    monkeypatch.setattr(settings, "output_dir", str(tmp_path / "out"))


def test_run_lifecycle():
    rid = storage.create_run("task")
    assert storage.get_run(rid)["status"] == "queued"
    storage.update_run(rid, status="done", passed=1, tokens=42)
    run = storage.get_run(rid)
    assert run["status"] == "done"
    assert run["passed"] == 1
    assert run["tokens"] == 42
    assert storage.list_runs()[0]["id"] == rid


def test_unknown_column_rejected():
    rid = storage.create_run("task")
    with pytest.raises(ValueError):
        storage.update_run(rid, nope=1)


def test_missing_run():
    assert storage.get_run("missing") is None


def test_artifacts_and_zip():
    state = initial_state("task", 3)
    state.update(code="x = 1\n", tests="def test_x():\n    pass\n", dockerfile="FROM x\n", ci="name: ci\n")
    root = storage.save_artifacts("abc", state)
    data = storage.make_zip(root)
    assert data[:2] == b"PK"