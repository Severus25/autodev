import pandas as pd
import streamlit as st

from autodev import service, storage
from autodev.config import settings

st.set_page_config(page_title="AutoDev", layout="wide")
st.title("AutoDev: multi-agent software engineering")

with st.sidebar:
    max_iters = st.slider("Max repair iterations", 1, 8, settings.max_iters)
    st.write(f"Model: {settings.model}")
    st.write(f"Sandbox: {settings.sandbox}")
    st.subheader("History")
    for r in storage.list_runs(10):
        icon = "✅" if r["passed"] else "❌" if r["status"] == "done" else "⏳"
        st.caption(f"{icon} {r['id']} · {r['task'][:40]}")

DEFAULT = (
    "Implement a function slugify(text) that lowercases, strips punctuation, and joins words with hyphens. "
    "Module: solution.py"
)
task = st.text_area("Describe the module to build", value=DEFAULT, height=120)


def render(rid, state):
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Tests", "PASSED" if state["passed"] else "FAILED")
    c2.metric("Iterations", state["iteration"])
    c3.metric("Tokens", state["tokens"])
    c4.metric("Est. cost", f"${state['cost']:.4f}")
    tabs = st.tabs(["Spec", "Tests", "Code", "Review", "Security", "DevOps", "Metrics"])
    with tabs[0]:
        st.markdown(state["spec"])
    with tabs[1]:
        st.code(state["tests"], language="python")
    with tabs[2]:
        st.code(state["code"], language="python")
        st.text(state["output"])
    with tabs[3]:
        st.markdown(state["review"])
    with tabs[4]:
        st.markdown(state["security_report"])
    with tabs[5]:
        st.code(state["dockerfile"], language=None)
        st.code(state["ci"], language="yaml")
    with tabs[6]:
        st.dataframe(pd.DataFrame(state["metrics"]))
    path = storage.get_run(rid)["artifacts_path"]
    st.download_button(
        "Download project (zip)",
        storage.make_zip(path),
        file_name=f"autodev_{rid}.zip",
        mime="application/zip",
    )


if st.button("Run agents", type="primary") and task.strip():
    timeline = st.empty()
    lines = []

    def on_event(event, state):
        if event["type"] == "node":
            lines.append(
                f"**{event['node']}**: {event['message']} (tokens {event['tokens']}, ${event['cost']:.4f})"
            )
            timeline.markdown("\n\n".join(lines))

    with st.spinner("Agents working..."):
        try:
            rid, state = service.execute(task.strip(), max_iters, on_event=on_event)
            st.session_state["result"] = (rid, state)
        except Exception as exc:
            st.error(str(exc))
            st.stop()

if "result" in st.session_state:
    render(*st.session_state["result"])