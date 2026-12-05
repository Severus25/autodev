from autodev import llm
from autodev.agents.revise_tests import revise_tests
from autodev.agents.tester import tester
from autodev.state import initial_state
from autodev.utils.sanitize import is_valid_python, sanitize_solution, sanitize_tests, trim_to_valid

GOOD = "from solution import f\n\n\ndef test_a():\n    assert f() == 1\n"


def base(**kw):
    s = initial_state("t", 3)
    s.update(kw)
    return s


def test_trailing_test_output_is_trimmed():
    out = sanitize_tests(GOOD + "\n1 failed in 0.14s\n")
    assert is_valid_python(out)
    assert "def test_a" in out
    assert "1 failed" not in out


def test_trailing_prose_is_trimmed_from_solution():
    out = sanitize_solution("def f():\n    return 1\n\nHere is the explanation.\n")
    assert is_valid_python(out)
    assert "def f" in out
    assert "explanation" not in out


def test_unfixable_code_is_returned_unchanged():
    assert trim_to_valid("def (") is None
    assert sanitize_tests("def (") == "def ("


def test_valid_code_is_untouched_by_trim():
    assert trim_to_valid(GOOD) == GOOD


def test_revision_with_pasted_output_is_trimmed_and_accepted(monkeypatch):
    reply = (
        "VERDICT: TEST_WRONG - bad value\n```python\nfrom solution import f\n\n\n"
        "def test_a():\n    assert f() == 2\n\n1 failed in 0.14s\n```"
    )
    monkeypatch.setattr(llm, "ask", lambda *a, **k: (reply, 7))
    out = revise_tests(base(tests=GOOD, code="def f():\n    return 2\n", spec="s", output="E assert 1 == 2"))
    assert is_valid_python(out["tests"])
    assert "== 2" in out["tests"]
    assert "1 failed" not in out["tests"]
    assert "tests revised" in out["log"][-1]


def test_unparseable_revision_keeps_original_tests(monkeypatch):
    reply = "```python\ndef test_a(:\n    assert f() ==\n```"
    monkeypatch.setattr(llm, "ask", lambda *a, **k: (reply, 7))
    out = revise_tests(base(tests=GOOD, code="x", spec="s", output="o"))
    assert out["tests"] == GOOD
    assert "not valid Python" in out["log"][-1]


def test_tester_retries_once_on_invalid_output(monkeypatch):
    replies = ["```python\ndef test_a(:\n    pass\n```", "```python\n" + GOOD + "```"]
    calls = []

    def fake(system, user, agent="", model=None):
        calls.append(user)
        return replies[len(calls) - 1], 5

    monkeypatch.setattr(llm, "ask", fake)
    out = tester(base(task="t", spec="s"))
    assert is_valid_python(out["tests"])
    assert len(calls) == 2
    assert "not valid Python" in calls[1]
    assert out["tokens"] == 10


def test_tester_does_not_retry_valid_output(monkeypatch):
    calls = []

    def fake(system, user, agent="", model=None):
        calls.append(user)
        return "```python\n" + GOOD + "```", 5

    monkeypatch.setattr(llm, "ask", fake)
    out = tester(base(task="t", spec="s"))
    assert len(calls) == 1
    assert out["tokens"] == 5