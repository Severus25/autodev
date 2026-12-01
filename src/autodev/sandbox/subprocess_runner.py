import os
import subprocess
import sys
import tempfile

from autodev.sandbox.base import Runner

SENSITIVE = ("KEY", "TOKEN", "SECRET", "PASSWORD")


def clean_env():
    env = {k: v for k, v in os.environ.items() if not any(w in k.upper() for w in SENSITIVE)}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


class SubprocessRunner(Runner):
    def __init__(self, timeout=60):
        self.timeout = timeout

    def run(self, code, tests):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            with open(os.path.join(d, "solution.py"), "w", encoding="utf-8") as f:
                f.write(code)
            with open(os.path.join(d, "test_solution.py"), "w", encoding="utf-8") as f:
                f.write(tests)
            try:
                r = subprocess.run(
                    [sys.executable, "-m", "pytest", "-q", "-x", "--tb=short", "-p", "no:cacheprovider"],
                    cwd=d,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=self.timeout,
                    env=clean_env(),
                )
            except subprocess.TimeoutExpired:
                return False, f"TIMEOUT: tests exceeded {self.timeout}s"
        return r.returncode == 0, (r.stdout + r.stderr)[-3000:]