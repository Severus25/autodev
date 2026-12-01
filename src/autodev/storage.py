import io
import json
import os
import sqlite3
import time
import uuid
import zipfile
from contextlib import contextmanager

from autodev.config import settings

SCHEMA = (
    "CREATE TABLE IF NOT EXISTS runs ("
    "id TEXT PRIMARY KEY, task TEXT, status TEXT, passed INTEGER, iterations INTEGER, tokens INTEGER, "
    "cost REAL, created REAL, artifacts_path TEXT, result TEXT, error TEXT)"
)

COLUMNS = {"status", "passed", "iterations", "tokens", "cost", "artifacts_path", "result", "error"}


@contextmanager
def _conn():
    folder = os.path.dirname(settings.db_path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    conn = sqlite3.connect(settings.db_path, timeout=30)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute(SCHEMA)
        yield conn
        conn.commit()
    finally:
        conn.close()


def create_run(task):
    run_id = uuid.uuid4().hex[:8]
    with _conn() as c:
        c.execute(
            "INSERT INTO runs (id, task, status, created) VALUES (?, ?, ?, ?)",
            (run_id, task, "queued", time.time()),
        )
    return run_id


def update_run(run_id, **fields):
    bad = set(fields) - COLUMNS
    if bad:
        raise ValueError(f"unknown columns: {bad}")
    if not fields:
        return
    sets = ", ".join(f"{k}=?" for k in fields)
    with _conn() as c:
        c.execute(f"UPDATE runs SET {sets} WHERE id=?", [*fields.values(), run_id])


def get_run(run_id):
    with _conn() as c:
        row = c.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
    if row is None:
        return None
    data = dict(row)
    if data.get("result"):
        data["result"] = json.loads(data["result"])
    return data


def list_runs(limit=50):
    with _conn() as c:
        rows = c.execute(
            "SELECT id, task, status, passed, iterations, tokens, cost, created "
            "FROM runs ORDER BY created DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def _metrics_table(metrics):
    lines = ["| Agent | Seconds | Tokens | Cost USD |", "|---|---|---|---|"]
    for m in metrics:
        lines.append(f"| {m['agent']} | {m['seconds']} | {m['tokens']} | {m['cost']} |")
    return "\n".join(lines)


def save_artifacts(run_id, state):
    root = os.path.join(settings.output_dir, run_id)
    os.makedirs(os.path.join(root, ".github", "workflows"), exist_ok=True)
    report = (
        f"# {state['task']}\n\n## Spec\n{state['spec']}\n\n## Review\n{state['review']}\n\n"
        f"## Last test output\n```\n{state['output']}\n```\n\n"
        f"Passed: {state['passed']} | Iterations: {state['iteration']} | "
        f"Tokens: {state['tokens']} | Est. cost: ${state['cost']}\n\n"
        f"## Metrics\n{_metrics_table(state['metrics'])}\n"
    )
    files = {
        "solution.py": state["code"],
        "test_solution.py": state["tests"],
        "Dockerfile": state["dockerfile"],
        os.path.join(".github", "workflows", "ci.yml"): state["ci"],
        "SECURITY.md": f"# Security report\n\n{state['security_report']}\n",
        "REPORT.md": report,
    }
    for name, content in files.items():
        with open(os.path.join(root, name), "w", encoding="utf-8") as f:
            f.write(content)
    return root


def make_zip(root):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for folder, _, names in os.walk(root):
            for name in names:
                full = os.path.join(folder, name)
                z.write(full, os.path.relpath(full, root))
    return buf.getvalue()