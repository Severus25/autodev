from autodev.state import initial_state
from autodev.viz import log_html, next_node, stats_html, stepper, verification


def base(**kw):
    s = initial_state("t", 3)
    s.update(kw)
    return s


def test_next_node_linear_steps():
    s = base()
    assert next_node("architect", s) == "tester"
    assert next_node("tester", s) == "coder"
    assert next_node("coder", s) == "runner"
    assert next_node("revise_tests", s) == "runner"
    assert next_node("reviewer", s) == "devops"
    assert next_node("devops", s) is None


def test_next_node_runner_routes():
    assert next_node("runner", base(passed=True, iteration=1)) == "security"
    assert next_node("runner", base(passed=False, iteration=1)) == "coder"
    assert next_node("runner", base(passed=False, iteration=2, test_revisions=0)) == "revise_tests"
    assert next_node("runner", base(passed=False, iteration=2, test_revisions=1)) == "coder"
    assert next_node("runner", base(passed=False, iteration=3)) == "security"


def test_next_node_security_routes():
    assert next_node("security", base(security_feedback="x")) == "coder"
    assert next_node("security", base()) == "reviewer"


def test_stepper_states():
    out = stepper({"architect": 1, "runner": 2}, "coder", False)
    assert out.count('class="step done"') == 2
    assert out.count('class="step active"') == 1
    assert out.count('class="step pending"') == 4
    assert out.count('class="step skipped"') == 1
    assert "×2" in out
    assert "FAIL" in out


def test_stepper_runner_pass_tag():
    out = stepper({"runner": 1}, None, True)
    assert "PASS" in out
    assert "FAIL" not in out


def test_stats_html():
    out = stats_html(12.4, 12345, 3, "passed")
    assert "12s" in out
    assert "12,345" in out
    assert '<div class="v">3</div>' in out
    assert "passed" in out


def test_log_html_escapes_and_caps():
    lines = [f"<b>{i}</b>" for i in range(30)]
    out = log_html(lines)
    assert "<b>" not in out
    assert "&lt;b&gt;29" in out
    assert "&lt;b&gt;0&lt;" not in out


def test_verification_counts():
    rows = [
        {"self_passed": True, "hidden_passed": True},
        {"self_passed": True, "hidden_passed": False},
        {"self_passed": False, "hidden_passed": True},
        {"self_passed": False, "hidden_passed": True},
        {"self_passed": False, "hidden_passed": False},
    ]
    assert verification(rows) == (1, 1, 2, 1)