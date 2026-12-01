from autodev import graph, llm
from autodev.config import settings
from autodev.graph import route_after_runner, route_after_security
from autodev.state import initial_state


def base(**kw):
    s = initial_state("t", 3)
    s.update(kw)
    return s


def test_runner_routes():
    assert route_after_runner(base(passed=True, iteration=1)) == "security"
    assert route_after_runner(base(passed=False, iteration=1)) == "coder"
    assert route_after_runner(base(passed=False, iteration=3)) == "security"


def test_security_routes():
    assert route_after_security(base(security_feedback="x")) == "coder"
    assert route_after_security(base()) == "reviewer"


def test_pipeline_repairs(monkeypatch):
    monkeypatch.setattr(settings, "sandbox", "subprocess")
    calls = {"coder": 0}

    def fake(system, user, agent="", model=None):
        if agent == "coder":
            calls["coder"] += 1
            body = "def add(a, b):\n    return a - b\n" if calls["coder"] == 1 else "def add(a, b):\n    return a + b\n"
            return f"```python\n{body}```", 10
        if agent == "tester":
            return "```python\nfrom solution import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n```", 10
        if agent == "devops":
            return "no sections here", 10
        return "ok", 10

    monkeypatch.setattr(llm, "ask", fake)
    final = None
    for _, _, final in graph.iter_run("add two numbers", max_iters=3):
        pass
    assert final["passed"] is True
    assert final["iteration"] == 2
    assert calls["coder"] == 2
    assert len(final["metrics"]) == 9
    assert "FROM python" in final["dockerfile"]


def test_cap_stops_loop(monkeypatch):
    monkeypatch.setattr(settings, "sandbox", "subprocess")

    def fake(system, user, agent="", model=None):
        if agent == "coder":
            return "```python\ndef add(a, b):\n    return 0\n```", 5
        if agent == "tester":
            return "```python\nfrom solution import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n```", 5
        return "x", 5

    monkeypatch.setattr(llm, "ask", fake)
    final = None
    for _, _, final in graph.iter_run("add", max_iters=2):
        pass
    assert final["passed"] is False
    assert final["iteration"] == 2

def test_runner_routes_to_revision():
    assert route_after_runner(base(passed=False, iteration=2, test_revisions=0)) == "revise_tests"
    assert route_after_runner(base(passed=False, iteration=2, test_revisions=1)) == "coder"


def test_revise_keeps_tests_when_output_empty(monkeypatch):
    from autodev.agents.revise_tests import revise_tests

    monkeypatch.setattr(llm, "ask", lambda *a, **k: ("", 5))
    s = base(tests="from solution import f\n\n\ndef test_x():\n    assert f() == 1\n", code="x", spec="y", output="z")
    out = revise_tests(s)
    assert out["tests"] == s["tests"]
    assert out["test_revisions"] == 1

def test_pipeline_revises_wrong_tests(monkeypatch):
    monkeypatch.setattr(settings, "sandbox", "subprocess")
    good = "```python\nfrom solution import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n```"
    bad = good.replace("== 3", "== 4")

    def fake(system, user, agent="", model=None):
        if agent == "tester":
            return bad, 10
        if agent == "revise_tests":
            return good, 10
        if agent == "coder":
            return "```python\ndef add(a, b):\n    return a + b\n```", 10
        if agent == "devops":
            return "none", 10
        return "ok", 10

    monkeypatch.setattr(llm, "ask", fake)
    final = None
    for _, _, final in graph.iter_run("add", max_iters=4):
        pass
    assert final["passed"] is True
    assert final["test_revisions"] == 1
    assert final["iteration"] == 3