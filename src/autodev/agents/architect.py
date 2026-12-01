from autodev import llm
from autodev.utils.sanitize import strip_implementation

SYSTEM = (
    "You are a software architect. Produce a concise spec for a single Python module named solution.py "
    "(standard library only): exact function and class signatures, behaviors, input validation rules, and "
    "edge cases. Rules must be unambiguous and must not contradict each other. Include exactly 4 concrete "
    "examples in the form f(input) == output. Before finishing, apply your rules to each example step by "
    "step and fix or remove any example that does not follow from the rules. Do NOT include any "
    "implementation, steps for implementing, or function bodies; signatures with docstrings only."
)


def architect(s):
    out, t = llm.ask(SYSTEM, s["task"], agent="architect")
    return {
        "spec": strip_implementation(out),
        "tokens": s["tokens"] + t,
        "log": s["log"] + ["architect: spec created"],
    }