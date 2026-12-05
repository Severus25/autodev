import re

from autodev import llm
from autodev.utils.code_extract import extract_code
from autodev.utils.sanitize import is_valid_python, sanitize_tests

SYSTEM = (
    "You are a QA lead. The specification is the source of truth. A test run failed. For EACH failing "
    "assertion, first write one line: `VERDICT: TEST_WRONG - <reason>` if the expected value contradicts the "
    "spec rules, another assertion, or the spec's own examples, or `VERDICT: CODE_WRONG - <reason>` if the "
    "code violates the spec. If two parts of the spec conflict, prefer the Behaviors and rules over the "
    "examples. Then output the full pytest file in one python code block, fixing only TEST_WRONG "
    "assertions. The code block must contain only valid Python: never paste test output or commentary "
    "into it. Never weaken or delete an assertion just to make the code pass. The first line of the file "
    "must be `from solution import ...`."
)


def failing_lines(output):
    keep = []
    for ln in output.splitlines():
        if ln.startswith("E ") or re.match(r"test_solution\.py:\d+", ln):
            keep.append(ln)
    return "\n".join(keep[:12])


def revise_tests(s):
    user = (
        f"Spec:\n{s['spec']}\n\nSolution:\n{s['code']}\n\nTests:\n{s['tests']}\n\n"
        f"Failing assertion details:\n{failing_lines(s['output'])}\n\nFull output:\n{s['output']}"
    )
    out, t = llm.ask(SYSTEM, user, agent="revise_tests")
    new = sanitize_tests(extract_code(out))
    verdicts = [ln.strip() for ln in out.splitlines() if ln.strip().startswith("VERDICT")]
    valid = is_valid_python(new) and "def test" in new
    changed = valid and new.strip() != s["tests"].strip()
    if changed:
        note = "revise_tests: tests revised"
    elif not valid and "def test" in new:
        note = "revise_tests: tests kept (revision was not valid Python)"
    elif verdicts:
        note = f"revise_tests: tests kept ({verdicts[0][:90]})"
    else:
        note = "revise_tests: tests kept (no verdict returned)"
    return {
        "tests": new if changed else s["tests"],
        "test_revisions": s["test_revisions"] + 1,
        "tokens": s["tokens"] + t,
        "log": s["log"] + [note],
    }