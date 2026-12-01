import json

from autodev import graph, storage, tracing


def execute(task, max_iters=None, run_id=None, on_event=None):
    emit = on_event or (lambda event, state: None)
    rid = run_id or storage.create_run(task)
    storage.update_run(rid, status="running")
    state = None
    try:
        for node, update, state in graph.iter_run(task, max_iters, callbacks=tracing.get_callbacks()):
            log = update.get("log") or [""]
            emit(
                {
                    "type": "node",
                    "node": node,
                    "message": log[-1],
                    "iteration": state["iteration"],
                    "passed": state["passed"],
                    "tokens": state["tokens"],
                    "cost": state["cost"],
                },
                state,
            )
        path = storage.save_artifacts(rid, state)
        storage.update_run(
            rid,
            status="done",
            passed=int(state["passed"]),
            iterations=state["iteration"],
            tokens=state["tokens"],
            cost=state["cost"],
            artifacts_path=path,
            result=json.dumps(state),
        )
        emit(
            {
                "type": "done",
                "run_id": rid,
                "passed": state["passed"],
                "iterations": state["iteration"],
                "tokens": state["tokens"],
                "cost": state["cost"],
            },
            state,
        )
        return rid, state
    except Exception as exc:
        storage.update_run(rid, status="error", error=str(exc))
        emit({"type": "error", "message": str(exc)}, state or {})
        raise