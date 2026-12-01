from typing import Any, Dict, List, TypedDict


class State(TypedDict):
    task: str
    max_iters: int
    spec: str
    tests: str
    code: str
    output: str
    passed: bool
    iteration: int
    security_report: str
    security_feedback: str
    security_loops: int
    test_revisions: int
    review: str
    dockerfile: str
    ci: str
    tokens: int
    cost: float
    log: List[str]
    metrics: List[Dict[str, Any]]


def initial_state(task, max_iters):
    return {
        "task": task,
        "max_iters": max_iters,
        "spec": "",
        "tests": "",
        "code": "",
        "output": "",
        "passed": False,
        "iteration": 0,
        "security_report": "",
        "security_feedback": "",
        "security_loops": 0,
        "test_revisions": 0,
        "review": "",
        "dockerfile": "",
        "ci": "",
        "tokens": 0,
        "cost": 0.0,
        "log": [],
        "metrics": [],
    }