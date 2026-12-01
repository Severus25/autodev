from autodev import llm
from autodev.utils.code_extract import extract_code
from autodev.utils.sanitize import sanitize_tests

SYSTEM = (
    "You are a QA engineer. Write a pytest file whose first line is `from solution import <names>`. "
    "Write 4 to 8 small tests. Do NOT define or implement the function under test in this file. Take every "
    "expected value ONLY from the rules and examples in the spec. If an example contradicts a stated rule, "
    "follow the rule and skip that example. Each assertion must be verifiable by hand. No network, files or "
    "randomness. Output exactly one python code block."
)


def tester(s):
    out, t = llm.ask(SYSTEM, f"Task:\n{s['task']}\n\nSpec:\n{s['spec']}", agent="tester")
    return {
        "tests": sanitize_tests(extract_code(out)),
        "tokens": s["tokens"] + t,
        "log": s["log"] + ["tester: tests written"],
    }