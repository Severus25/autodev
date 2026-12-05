import time
from functools import lru_cache

from langgraph.graph import END, StateGraph

from autodev import llm
from autodev.agents.architect import architect
from autodev.agents.coder import coder
from autodev.agents.devops import devops
from autodev.agents.reviewer import reviewer
from autodev.agents.revise_tests import revise_tests
from autodev.agents.runner import runner
from autodev.agents.security import security
from autodev.agents.tester import tester
from autodev.config import settings
from autodev.state import State, initial_state
from autodev.utils.code_extract import extract_code
from autodev.utils.sanitize import sanitize_solution

NODES = {
    "architect": architect,
    "tester": tester,
    "coder": coder,
    "runner": runner,
    "security": security,
    "reviewer": reviewer,
    "devops": devops,
    "revise_tests": revise_tests,
}

SINGLE_SYSTEM = (
    "You are a senior Python engineer. Write a single module solution.py (standard library only) that "
    "implements the task. Output exactly one python code block."
)


def instrument(name, fn):
    def wrapper(s):
        t0 = time.time()
        out = fn(s)
        tokens = out.get("tokens", s["tokens"])
        delta = tokens - s["tokens"]
        entry = {
            "agent": name,
            "seconds": round(time.time() - t0, 2),
            "tokens": delta,
            "cost": round(llm.estimate_cost(delta), 6),
        }
        out["metrics"] = list(s["metrics"]) + [entry]
        out["cost"] = round(llm.estimate_cost(tokens), 6)
        return out

    wrapper.__name__ = name
    return wrapper

REVISE_AFTER = 2

def route_after_runner(s):
    if s["passed"] or s["iteration"] >= s["max_iters"]:
        return "security"
    if s["iteration"] >= REVISE_AFTER and s["test_revisions"] < 1:
        return "revise_tests"
    return "coder"


def route_after_security(s):
    return "coder" if s["security_feedback"] else "reviewer"


def build_graph():
    g = StateGraph(State)
    for name, fn in NODES.items():
        g.add_node(name, instrument(name, fn))
    g.set_entry_point("architect")
    g.add_edge("architect", "tester")
    g.add_edge("tester", "coder")
    g.add_edge("coder", "runner")
    g.add_conditional_edges("runner", route_after_runner, {"coder": "coder", "revise_tests": "revise_tests", "security": "security"},)
    g.add_edge("revise_tests", "runner")    
    g.add_conditional_edges("security", route_after_security, {"coder": "coder", "reviewer": "reviewer"})
    g.add_edge("reviewer", "devops")
    g.add_edge("devops", END)
    return g.compile()


@lru_cache(maxsize=1)
def get_app():
    return build_graph()


def iter_run(task, max_iters=None, callbacks=None):
    state = initial_state(task, max_iters or settings.max_iters)
    config = {"recursion_limit": 100}
    if callbacks:
        config["callbacks"] = callbacks
    for chunk in get_app().stream(dict(state), config, stream_mode="updates"):
        for node, update in chunk.items():
            if not isinstance(update, dict):
                continue
            state.update(update)
            yield node, update, dict(state)


def single_shot(task):
    t0 = time.time()
    state = initial_state(task, 1)
    out, tokens = llm.ask(SINGLE_SYSTEM, task, agent="single")
    cost = round(llm.estimate_cost(tokens), 6)
    state.update(
        {
            "code": sanitize_solution(extract_code(out)),
            "tokens": tokens,
            "cost": cost,
            "iteration": 1,
            "log": ["single: code generated"],
            "metrics": [
                {"agent": "single", "seconds": round(time.time() - t0, 2), "tokens": tokens, "cost": cost}
            ],
        }
    )
    return state