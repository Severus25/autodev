from fastapi.testclient import TestClient

from api import main
from autodev.config import settings
from autodev.state import initial_state


def make_client(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "db_path", str(tmp_path / "api.db"))
    monkeypatch.setattr(settings, "output_dir", str(tmp_path / "out"))
    return TestClient(main.app)


def test_index_is_served(tmp_path, monkeypatch):
    res = make_client(tmp_path, monkeypatch).get("/")
    assert res.status_code == 200
    assert "AutoDev" in res.text


def test_static_assets_are_served(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    for name in ("app.js", "lib.js", "styles.css"):
        assert client.get(f"/web/{name}").status_code == 200


def test_status_shape(tmp_path, monkeypatch):
    body = make_client(tmp_path, monkeypatch).get("/api/status").json()
    assert body["ollama"] in {"ok", "missing", "offline"}
    assert body["model"] == settings.model
    assert body["max_iters"] == settings.max_iters


def test_benchmark_returns_a_dict(tmp_path, monkeypatch):
    assert isinstance(make_client(tmp_path, monkeypatch).get("/api/benchmark").json(), dict)


def test_run_events_carry_artifacts_and_next_step(tmp_path, monkeypatch):
    def fake_execute(task, max_iters=None, run_id=None, on_event=None):
        state = initial_state(task, 3)
        state.update(spec="SPEC", code="CODE", passed=True, iteration=1)
        node = {
            "type": "node",
            "node": "architect",
            "message": "architect: spec created",
            "iteration": 0,
            "passed": False,
            "tokens": 5,
            "cost": 0.0,
        }
        on_event(node, state)
        done = {"type": "done", "run_id": run_id, "passed": True, "iterations": 1, "tokens": 5, "cost": 0.0}
        on_event(done, state)
        return run_id, state

    monkeypatch.setattr(main.service, "execute", fake_execute)
    client = make_client(tmp_path, monkeypatch)
    run_id = client.post("/runs", json={"task": "implement something"}).json()["id"]
    with client.stream("GET", f"/runs/{run_id}/stream") as res:
        text = "".join(res.iter_text())
    assert '"node": "architect"' in text
    assert '"spec": "SPEC"' in text
    assert '"next": "tester"' in text
    assert '"type": "done"' in text


def test_unknown_run_returns_404(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    assert client.get("/runs/nope").status_code == 404
    assert client.get("/runs/nope/stream").status_code == 404
