from autodev import llm

SYSTEM = (
    "You are a software architect. Produce a concise spec for a single Python module named solution.py "
    "(standard library only): exact function and class signatures, behaviors, input validation rules, and "
    "edge cases. No implementation code."
)


def architect(s):
    out, t = llm.ask(SYSTEM, s["task"], agent="architect")
    return {"spec": out, "tokens": s["tokens"] + t, "log": s["log"] + ["architect: spec created"]}