import asyncio
import json
import threading

from fastapi import FastAPI, HTTPException
from fastapi.responses import Response, StreamingResponse

from api.schemas import RunCreated, RunRequest
from autodev import service, storage
from autodev.config import settings

app = FastAPI(title="AutoDev API")
EVENTS = {}


def _worker(run_id, task, max_iters):
    def on_event(event, state):
        EVENTS[run_id].append(event)

    try:
        service.execute(task, max_iters, run_id=run_id, on_event=on_event)
    except Exception:
        pass


@app.get("/health")
def health():
    return {"status": "ok", "model": settings.model, "sandbox": settings.sandbox}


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