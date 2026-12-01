import json
import os
import subprocess
import sys
import tempfile

from autodev import llm

SYSTEM = (
    "You are an application security engineer. Triage the Bandit findings for the given code: mark each as "
    "real risk or false positive with one line of reasoning and a fix suggestion. Max 6 bullets."
)


def run_bandit(code):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        path = os.path.join(d, "solution.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write(code)
        try:
            r = subprocess.run(
                [sys.executable, "-m", "bandit", "-f", "json", "-q", "-s", "B101", path],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=60,
            )
            data = json.loads(r.stdout)
        except (subprocess.TimeoutExpired, OSError, json.JSONDecodeError):
            return None
    return [
        {
            "severity": i.get("issue_severity", "LOW"),
            "test_id": i.get("test_id", ""),
            "text": i.get("issue_text", ""),
            "line": i.get("line_number", 0),
        }
        for i in data.get("results", [])
    ]


def _fmt(findings):
    return "\n".join(f"- [{f['severity']}] {f['test_id']} line {f['line']}: {f['text']}" for f in findings)


def security(s):
    findings = run_bandit(s["code"])
    tokens = s["tokens"]
    feedback = ""
    if findings is None:
        report = "Bandit unavailable; scan skipped."
        note = "security: scan skipped"
    elif not findings:
        report = "Bandit: no findings."
        note = "security: clean"
    else:
        listing = _fmt(findings)
        triage, t = llm.ask(
            SYSTEM, f"Code:\n{s['code']}\n\nBandit findings:\n{listing}", agent="security"
        )
        tokens += t
        report = f"{listing}\n\nTriage:\n{triage}"
        high = [f for f in findings if f["severity"] == "HIGH"]
        if high and s["passed"] and s["security_loops"] < 1:
            feedback = _fmt(high)
        note = f"security: {len(findings)} findings, {len(high)} high"
    return {
        "security_report": report,
        "security_feedback": feedback,
        "security_loops": s["security_loops"] + (1 if feedback else 0),
        "tokens": tokens,
        "log": s["log"] + [note],
    }