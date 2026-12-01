from autodev import llm
from autodev.utils.code_extract import extract_code

SYSTEM = (
    "You are a senior Python engineer. Write solution.py (standard library only) so that all given tests pass. "
    "Output exactly one python code block with the full module."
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
            prompt += f"\nTest failure output:\n{s['output']}\n\nFix the code so all tests pass."
    out, t = llm.ask(SYSTEM, prompt, agent="coder")
    return {
        "code": extract_code(out),
        "security_feedback": "",
        "tokens": s["tokens"] + t,
        "log": s["log"] + [f"coder: attempt {s['iteration'] + 1}"],
    }