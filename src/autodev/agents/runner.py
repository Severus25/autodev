from autodev.sandbox import get_runner


def runner(s):
    passed, output = get_runner().run(s["code"], s["tests"])
    return {
        "passed": passed,
        "output": output,
        "iteration": s["iteration"] + 1,
        "log": s["log"] + [f"runner: {'PASS' if passed else 'FAIL'}"],
    }