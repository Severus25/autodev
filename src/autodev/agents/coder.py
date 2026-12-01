from autodev import llm
from autodev.agents.revise_tests import failing_lines
from autodev.utils.code_extract import extract_code
from autodev.utils.sanitize import sanitize_solution

SYSTEM = (
    "You are a senior Python engineer. Write solution.py (standard library only) so that all given tests "
    "pass. Output exactly one python code block containing only the module: no tests, no assert statements, "
    "no example usage, no `if __name__ == '__main__'` block."
)


def coder(s):
    prompt = f"Task:\n{s['task']}\n\nSpec:\n{s['spec']}\n\nTests:\n{s['tests']}\n"
    if s["code"]:
        prompt += f"\nPrevious code:\n{s['code']}\n"
        if s["security_feedback"]:
            prompt += (
                f"\nSecurity findings to fix (all tests must still pass):\n{s['security_feedback']}\n"
            )
        else:
            prompt += (
                f"\nFailing assertion details:\n{failing_lines(s['output'])}\n\n"
                f"Full test output:\n{s['output']}\n\n"
                "The tests are the specification. Compare the actual value (left of ==) with the expected "
                "value (right of ==) and change the logic so the assertion passes. Do not resubmit the "
                "same code."
            )
    out, t = llm.ask(SYSTEM, prompt, agent="coder")
    return {
        "code": sanitize_solution(extract_code(out)),
        "security_feedback": "",
        "tokens": s["tokens"] + t,
        "log": s["log"] + [f"coder: attempt {s['iteration'] + 1}"],
    }