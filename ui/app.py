import html
import json
import os
import time
import urllib.request
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from autodev import service, storage
from autodev.config import settings
from autodev.viz import CSS, log_html, next_node, stats_html, stepper, verification

st.set_page_config(page_title="AutoDev", page_icon="🤖", layout="wide")
st.markdown("<style>" + CSS + "</style>", unsafe_allow_html=True)

RESULTS = Path(__file__).resolve().parent.parent / "eval" / "results"
MODES = ["single", "norepair", "full"]
LABELS = {
    "single": "1. Single-shot",
    "norepair": "2. Pipeline, no repair",
    "full": "3. Pipeline + repair",
}
EXAMPLES = {
    "Slugify": "Implement slugify(text) that lowercases and joins words with hyphens. Module: solution.py",
    "Palindrome check": "Implement function is_palindrome(s: str) -> bool that considers only alphanumeric characters and ignores case. An empty string is a palindrome. Module: solution.py",
    "Flatten nested lists": "Implement function flatten(items) that takes an arbitrarily nested list of integers and returns a flat list preserving order. Module: solution.py",
    "Longest common prefix": "Implement function longest_common_prefix(strs: list[str]) -> str; return an empty string for an empty list. Module: solution.py",
    "Merge intervals": "Implement function merge_intervals(intervals: list[list[int]]) -> list[list[int]] that merges overlapping and touching intervals and returns them sorted by start. Module: solution.py",
}
DOT = """digraph G {
  rankdir=LR; bgcolor="transparent";
  node [shape=box, style="rounded,filled", fillcolor="#1B2440", color="#7C5CFF", fontcolor="#E6EAF2", fontname="Helvetica"];
  edge [color="#8A94B8", fontcolor="#8A94B8", fontname="Helvetica", fontsize=10];
  Architect -> Tester -> Coder -> Runner;
  Runner -> Coder [label="fail"];
  Runner -> "Revise tests" [label="fail x2, once"];
  "Revise tests" -> Runner;
  Runner -> Security [label="pass or cap"];
  Security -> Coder [label="high finding, once"];
  Security -> Reviewer -> DevOps;
}"""


@st.cache_data(ttl=10, show_spinner=False)
def ollama_status():
    try:
        with urllib.request.urlopen(settings.ollama_url + "/api/tags", timeout=2) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except (OSError, ValueError):
        return "offline"
    names = [m.get("name", "") for m in data.get("models", [])]
    if settings.model in names or f"{settings.model}:latest" in names:
        return "ok"
    return "missing"


def load_results():
    latest = {}
    if not RESULTS.exists():
        return latest
    for path in sorted(RESULTS.glob("*.json"), key=lambda p: p.stat().st_mtime):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        latest[data["mode"]] = data
    return latest


def load_example():
    st.session_state["task"] = EXAMPLES[st.session_state["example"]]


def render_result(rid, state, key):
    counts = {}
    for m in state["metrics"]:
        counts[m["agent"]] = counts.get(m["agent"], 0) + 1
    seconds = sum(m["seconds"] for m in state["metrics"])
    attempts = state["iteration"]
    passed = state["passed"]
    st.markdown(stepper(counts, None, passed), unsafe_allow_html=True)
    st.markdown(
        stats_html(seconds, state["tokens"], attempts, "passed" if passed else "failed"),
        unsafe_allow_html=True,
    )
    left, right = st.columns([4, 1])
    if passed:
        plural = "s" if attempts != 1 else ""
        left.markdown(
            f'<div class="banner ok">✅ Tests passed after {attempts} attempt{plural}</div>',
            unsafe_allow_html=True,
        )
    else:
        left.markdown(
            f'<div class="banner bad">⚠️ Tests still failing after {attempts} attempts. '
            "The Code tab shows the last failure; failing runs are expected on a 3B model.</div>",
            unsafe_allow_html=True,
        )
    run = storage.get_run(rid)
    path = run["artifacts_path"] if run else None
    if path and os.path.isdir(path):
        right.download_button(
            "Download project",
            storage.make_zip(path),
            file_name=f"autodev_{rid}.zip",
            mime="application/zip",
            key=f"dl_{key}_{rid}",
        )
    tabs = st.tabs(["Code", "Tests", "Spec", "Review", "Security", "DevOps", "Metrics", "Log"])
    with tabs[0]:
        st.code(state["code"], language="python")
        with st.expander("Last test output"):
            st.code(state.get("output", ""), language=None)
    with tabs[1]:
        st.code(state["tests"], language="python")
    with tabs[2]:
        st.markdown(state["spec"])
    with tabs[3]:
        st.markdown(state["review"])
    with tabs[4]:
        st.markdown(state["security_report"])
    with tabs[5]:
        st.code(state["dockerfile"], language=None)
        st.code(state["ci"], language="yaml")
    with tabs[6]:
        df = pd.DataFrame(state["metrics"])
        grouped = df.groupby("agent", sort=False)[["seconds", "tokens"]].sum()
        c1, c2 = st.columns(2)
        c1.caption("Seconds per agent")
        c1.bar_chart(grouped["seconds"])
        c2.caption("Tokens per agent")
        c2.bar_chart(grouped["tokens"])
        st.dataframe(df, hide_index=True)
    with tabs[7]:
        st.code("\n".join(state.get("log", [])), language=None)


def run_live(task, max_iters):
    t0 = time.time()
    counts = {}
    lines = []
    flags = {"ok": False}
    pipe_ph = st.empty()
    stats_ph = st.empty()
    log_ph = st.empty()
    st.caption("The first model call loads the model into memory and can take about 30 seconds.")
    pipe_ph.markdown(stepper(counts, "architect", False), unsafe_allow_html=True)
    stats_ph.markdown(stats_html(0, 0, 0, "running"), unsafe_allow_html=True)

    def on_event(event, state):
        if event["type"] != "node":
            return
        node = event["node"]
        counts[node] = counts.get(node, 0) + 1
        if node == "runner":
            flags["ok"] = state["passed"]
        lines.append(f"[{time.strftime('%H:%M:%S')}] {event['message']}")
        pipe_ph.markdown(stepper(counts, next_node(node, state), flags["ok"]), unsafe_allow_html=True)
        stats_ph.markdown(
            stats_html(time.time() - t0, event["tokens"], state["iteration"], "running"),
            unsafe_allow_html=True,
        )
        log_ph.markdown(log_html(lines), unsafe_allow_html=True)

    try:
        rid, state = service.execute(task, max_iters, on_event=on_event)
    except Exception as exc:
        st.error(f"Run failed: {exc}")
        st.info("Check that Ollama is running (`ollama list`) and that the model is pulled.")
        st.stop()
    st.session_state["result"] = (rid, state)
    st.session_state["celebrate"] = "pass" if state["passed"] else "fail"
    st.rerun()


def render_benchmark():
    data = load_results()
    if not data:
        st.info("No benchmark results yet. Run `python -m eval.run_eval --mode full --seeds 3`.")
        return
    modes = [m for m in MODES if m in data]
    first = data[modes[0]]
    st.caption(
        f"{first['model']} · {first['tasks']} tasks · {first['seeds']} seeds per task · "
        "hidden tests are never shown to any agent"
    )
    base = data["single"]["pass_at_1"] if "single" in data else None
    for col, m in zip(st.columns(len(modes)), modes):
        delta = None
        if base is not None and m != "single":
            delta = f"{(data[m]['pass_at_1'] - base) * 100:+.0f} pts vs single-shot"
        col.metric(LABELS[m], f"{data[m]['pass_at_1']:.0%}", delta, delta_color="off")
    index = [LABELS[m] for m in modes]
    left, right = st.columns(2)
    left.caption("Hidden pass@1 (%)")
    left.bar_chart(pd.DataFrame({"pass@1": [data[m]["pass_at_1"] * 100 for m in modes]}, index=index))
    right.caption("Average seconds per task")
    right.bar_chart(pd.DataFrame({"seconds": [data[m]["avg_seconds"] for m in modes]}, index=index))
    summary = pd.DataFrame(
        [
            {
                "Mode": LABELS[m],
                "Hidden pass@1": f"{data[m]['pass_at_1']:.0%}",
                "Avg attempts": round(data[m]["avg_iterations"], 2),
                "Avg tokens": f"{data[m]['avg_tokens']:,.0f}",
                "Avg seconds": round(data[m]["avg_seconds"], 1),
            }
            for m in modes
        ]
    )
    st.dataframe(summary, hide_index=True)

    pipe_modes = [m for m in modes if m != "single"]
    if pipe_modes:
        st.subheader("Can the pipeline trust its own tests?")
        table = {}
        pooled = [0, 0, 0, 0]
        for m in pipe_modes:
            counts = verification(data[m]["rows"])
            table[LABELS[m]] = counts
            pooled = [a + b for a, b in zip(pooled, counts)]
        labels = [
            "Own tests pass, hidden pass",
            "Own tests pass, hidden fail (weak tests)",
            "Own tests fail, hidden pass (correct code rejected)",
            "Both fail",
        ]
        st.dataframe(pd.DataFrame(table, index=labels))
        both, self_only, hidden_only, neither = pooled
        if both + self_only and hidden_only + neither:
            st.markdown(
                '<div class="card"><h4>Reading the table</h4><p>'
                f"Passing its own tests predicted a hidden pass in <b>{both} of {both + self_only}</b> runs, "
                f"but <b>{hidden_only} of {hidden_only + neither}</b> runs that failed their own tests had code "
                "that passed the hidden tests. A failed self-test is a noisy signal for repair.</p></div>",
                unsafe_allow_html=True,
            )

    st.subheader("Hidden pass rate by task (%)")
    frames = {}
    for m in modes:
        per = {}
        for r in data[m]["rows"]:
            per.setdefault(r["id"], []).append(1 if r["hidden_passed"] else 0)
        frames[f"{m} %"] = pd.Series({k: sum(v) / len(v) * 100 for k, v in per.items()}).round(0)
    task_df = pd.DataFrame(frames)
    config = {
        c: st.column_config.ProgressColumn(c, min_value=0, max_value=100, format="%.0f")
        for c in task_df.columns
    }
    st.dataframe(task_df, column_config=config)


def render_architecture():
    st.graphviz_chart(DOT)
    cards = [
        ("Tests first", "The Tester sees only the spec, never the implementation, so tests are not fitted to the code."),
        (
            "Hidden-test evaluation",
            "Benchmark tests are never shown to any agent, which separates passing its own tests from passing hidden ones.",
        ),
        (
            "Bounded loops and guardrails",
            "Repair, test revision and security loops are capped, and AST sanitizers enforce structure a 3B model cannot be trusted with.",
        ),
    ]
    for col, (title, text) in zip(st.columns(3), cards):
        col.markdown(f'<div class="card"><h4>{title}</h4><p>{text}</p></div>', unsafe_allow_html=True)


def render_history():
    runs = storage.list_runs(50)
    if not runs:
        st.info("No runs yet. Run the pipeline from the Run tab.")
        return
    rows = []
    labels = {}
    for r in runs:
        outcome = "pass" if r["passed"] == 1 else "fail" if r["status"] == "done" else r["status"]
        when = datetime.fromtimestamp(r["created"]).strftime("%Y-%m-%d %H:%M")
        rows.append(
            {
                "id": r["id"],
                "when": when,
                "task": r["task"][:70],
                "result": outcome,
                "attempts": r["iterations"],
                "tokens": r["tokens"],
            }
        )
        labels[r["id"]] = f"{r['id']} · {outcome} · {r['task'][:40]}"
    st.dataframe(pd.DataFrame(rows), hide_index=True)
    options = [r["id"] for r in runs if r["status"] == "done"]
    if not options:
        return
    choice = st.selectbox("Open a run", options, format_func=lambda i: labels[i])
    run = storage.get_run(choice)
    if run and run["result"]:
        render_result(choice, run["result"], "hist")


with st.sidebar:
    st.markdown("### AutoDev")
    status = ollama_status()
    if status == "ok":
        st.success(f"Ollama online · {settings.model}")
    elif status == "missing":
        st.warning(f"Ollama is running but `{settings.model}` is not pulled. Run: `ollama pull {settings.model}`")
    else:
        st.error("Ollama is not reachable. Start the Ollama app, then refresh.")
    st.caption(f"Sandbox: {settings.sandbox}")
    st.markdown("**Pipeline**")
    st.markdown(
        "- Architect writes the spec\n- Tester writes tests first\n- Coder implements\n"
        "- Runner executes in isolation\n- Security scans with Bandit\n- Reviewer and DevOps finish"
    )
    st.caption("github.com/Severus25/autodev")

pills = [f"model · {settings.model}", f"sandbox · {settings.sandbox}", "LangGraph", "100% local", "no API key"]
st.markdown(
    '<div class="hero"><h1>AutoDev</h1><p>Multi-agent software engineering: tests-first generation, '
    "isolated execution and hidden-test evaluation, running fully local.</p>"
    + "".join(f'<span class="pill">{html.escape(p)}</span>' for p in pills)
    + "</div>",
    unsafe_allow_html=True,
)

tab_run, tab_bench, tab_arch, tab_hist = st.tabs(["▶ Run", "📊 Benchmark", "🧠 Architecture", "🗂 History"])

with tab_run:
    options = list(EXAMPLES)
    st.session_state.setdefault("task", EXAMPLES[options[0]])
    c1, c2 = st.columns([3, 2])
    c1.selectbox("Example tasks", options, key="example", on_change=load_example)
    max_iters = c2.slider("Max repair attempts", 1, 8, min(settings.max_iters, 8))
    st.text_area("Describe the module to build", key="task", height=110)
    if st.button("▶  Run pipeline", type="primary"):
        task_text = st.session_state["task"].strip()
        if len(task_text) < 5:
            st.warning("Describe the module you want, for example: Implement slugify(text) ...")
        else:
            run_live(task_text, max_iters)
    flag = st.session_state.pop("celebrate", None)
    if flag == "pass":
        st.toast("Tests passed", icon="✅")
    elif flag == "fail":
        st.toast("Run finished: tests still failing", icon="⚠️")
    result = st.session_state.get("result")
    if result:
        render_result(result[0], result[1], "run")
    else:
        st.markdown(stepper({}, None, False), unsafe_allow_html=True)
        st.caption("Pick an example and press Run to watch the agents work.")

with tab_bench:
    render_benchmark()

with tab_arch:
    render_architecture()

with tab_hist:
    render_history()