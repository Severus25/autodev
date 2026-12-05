import argparse
import json
import re
import time
from pathlib import Path

from autodev import graph
from autodev.config import settings
from autodev.sandbox import get_runner
from autodev.utils.sanitize import is_valid_python
from eval.tasks import TASKS

RESULTS = Path(__file__).resolve().parent / "results"


def run_one(mode, item, runner):
    t0 = time.time()
    error = ""
    state = None
    hidden_passed = False
    try:
        if mode == "single":
            state = graph.single_shot(item["prompt"])
        else:
            limit = 1 if mode == "norepair" else settings.max_iters
            for _, _, state in graph.iter_run(item["prompt"], limit):
                pass
        hidden_passed, _ = runner.run(state["code"], item["hidden"])
    except Exception as exc:
        error = str(exc)
    state = state or {}
    return {
        "id": item["id"],
        "hidden_passed": bool(hidden_passed),
        "self_passed": bool(state.get("passed", False)),
        "iterations": state.get("iteration", 0),
        "tokens": state.get("tokens", 0),
        "cost": state.get("cost", 0.0),
        "seconds": round(time.time() - t0, 1),
        "error": error,
        "tests_valid": is_valid_python(state.get("tests", "")),
    }


def summarize(mode, seeds, rows):
    n = len(rows) or 1
    return {
        "mode": mode,
        "model": settings.model,
        "tasks": len({r["id"] for r in rows}),
        "seeds": seeds,
        "pass_at_1": sum(r["hidden_passed"] for r in rows) / n,
        "avg_iterations": sum(r["iterations"] for r in rows) / n,
        "avg_tokens": sum(r["tokens"] for r in rows) / n,
        "avg_cost": sum(r["cost"] for r in rows) / n,
        "avg_seconds": sum(r["seconds"] for r in rows) / n,
        "errors": sum(1 for r in rows if r["error"]),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["single", "norepair", "full"], default="full")
    parser.add_argument("--model", default=None)
    parser.add_argument("--seeds", type=int, default=1)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--ids", nargs="*", default=None)
    args = parser.parse_args()

    if args.model:
        settings.model = args.model
    items = TASKS
    if args.ids:
        items = [t for t in items if t["id"] in args.ids]
    if args.limit:
        items = items[: args.limit]

    runner = get_runner()
    rows = []
    for seed in range(args.seeds):
        for item in items:
            row = run_one(args.mode, item, runner)
            row["seed"] = seed
            rows.append(row)
            print(row, flush=True)

    summary = summarize(args.mode, args.seeds, rows)
    summary["rows"] = rows
    RESULTS.mkdir(parents=True, exist_ok=True)
    model_slug = re.sub(r"[^A-Za-z0-9.-]+", "_", settings.model)
    path = RESULTS / f"{args.mode}_{model_slug}_{int(time.time())}.json"
    path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print({k: v for k, v in summary.items() if k != "rows"})
    print("saved:", path)


if __name__ == "__main__":
    main()