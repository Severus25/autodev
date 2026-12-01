from autodev import llm

SYSTEM = (
    "You are a staff engineer doing code review of solution.py only (not the tests). Give bullet points on: "
    "correctness risks, security, time/space complexity, and improvements. Max 6 bullets."
)


def reviewer(s):
    user = (
        f"Spec:\n{s['spec']}\n\nCode:\n{s['code']}\n\n"
        f"Test status: {'PASS' if s['passed'] else 'FAIL'}\n\nSecurity report:\n{s['security_report']}"
    )
    out, t = llm.ask(SYSTEM, user, agent="reviewer")
    return {"review": out, "tokens": s["tokens"] + t, "log": s["log"] + ["reviewer: done"]}