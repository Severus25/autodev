from autodev import llm
from autodev.utils.code_extract import extract_code

SYSTEM = (
    "You are a QA engineer. Write a pytest file that does `from solution import ...`. Cover happy paths, "
    "edge cases and invalid input. Tests must be deterministic, correct, and must not use network, files or "
    "randomness. Output exactly one python code block."
)


def tester(s):
    out, t = llm.ask(SYSTEM, f"Task:\n{s['task']}\n\nSpec:\n{s['spec']}", agent="tester")
    return {"tests": extract_code(out), "tokens": s["tokens"] + t, "log": s["log"] + ["tester: tests written"]}