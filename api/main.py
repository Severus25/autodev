import asyncio
import json
import threading
import urllib.request
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

from api.schemas import RunCreated, RunRequest
from autodev import service, storage
from autodev.config import settings
from autodev.viz import next_node

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
RESULTS = ROOT / "eval" / "results"

PAYLOAD = {
    "architect": ["spec"],
    "tester": ["tests"],
    "revise_tests": ["tests"],
    "coder": ["code"],
    "runner": ["output"],
    "security": ["security_report"],
    "reviewer": ["review"],
    "devops": ["dockerfile", "ci"],
}

app = FastAPI(title="AutoDev")
EVENTS = {}


def _worker(run_id, task, max_iters):
    def on_event(event, state):
        if event["type"] == "node":
            node = event["node"]
            event["data"] = {key: state.get(key, "") for key in PAYLOAD.get(node, [])}
            event["next"] = next_node(node, state)
        EVENTS[run_id].append(event)

    try:
        service.execute(task, max_iters, run_id=run_id, on_event=on_event)
    except Exception:
        pass


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(WEB / "index.html")


@app.get("/health")
def health():
    return {"status": "ok", "model": settings.model, "sandbox": settings.sandbox}


@app.get("/api/status")
def status():
    info = {"model": settings.model, "sandbox": settings.sandbox, "max_iters": settings.max_iters}
    try:
        with urllib.request.urlopen(settings.ollama_url + "/api/tags", timeout=2) as resp:
            tags = json.loads(resp.read().decode("utf-8"))
    except (OSError, ValueError):
        return {**info, "ollama": "offline"}
    names = [m.get("name", "") for m in tags.get("models", [])]
    ready = settings.model in names or f"{settings.model}:latest" in names
    return {**info, "ollama": "ok" if ready else "missing"}


@app.get("/api/benchmark")
def benchmark():
    latest = {}
    if RESULTS.exists():
        for path in sorted(RESULTS.glob("*.json"), key=lambda p: p.stat().st_mtime):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if "mode" in data:
                latest[data["mode"]] = data
    return latest


@app.post("/runs", response_model=RunCreated, status_code=202)
def create_run(req: RunRequest):
    run_id = storage.create_run(req.task)
    EVENTS[run_id] = []
    threading.Thread(target=_worker, args=(run_id, req.task, req.max_iters), daemon=True).start()
    return RunCreated(id=run_id)


@app.get("/runs")
def list_runs():
    return storage.list_runs()


@app.get("/runs/{run_id}/stream")
async def stream(run_id: str):
    if run_id not in EVENTS:
        raise HTTPException(status_code=404, detail="run not found or not active in this process")

    async def gen():
        i = 0
        while True:
            events = EVENTS[run_id]
            while i < len(events):
                event = events[i]
                i += 1
                yield f"data: {json.dumps(event)}\n\n"
                if event["type"] in ("done", "error"):
                    return
            await asyncio.sleep(0.4)

    return StreamingResponse(gen(), media_type="text/event-stream")


@app.get("/runs/{run_id}")
def get_run(run_id: str):
    run = storage.get_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="run not found")
    return run


@app.get("/runs/{run_id}/zip")
def get_zip(run_id: str):
    run = storage.get_run(run_id)
    if run is None or not run.get("artifacts_path"):
        raise HTTPException(status_code=404, detail="artifacts not available")
    return Response(
        content=storage.make_zip(run["artifacts_path"]),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="autodev_{run_id}.zip"'},
    )


if WEB.exists():
    app.mount("/web", StaticFiles(directory=WEB), name="web")
