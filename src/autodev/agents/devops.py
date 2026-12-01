import re

from autodev import llm
from autodev.utils.code_extract import extract_code

SYSTEM = (
    "You are a DevOps engineer. For a Python module solution.py with tests test_solution.py in the repo root, "
    "output exactly two sections. Section one starts with a line '### DOCKERFILE' followed by one fenced "
    "dockerfile block. Section two starts with a line '### CI' followed by one fenced GitHub Actions YAML "
    "block. Use python:3.12-slim and pytest."
)

DOCKERFILE = """FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir pytest
COPY solution.py test_solution.py ./
CMD ["python", "-m", "pytest", "-q"]
"""

CI = """name: ci
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install pytest
      - run: pytest -q
"""


def parse_sections(text):
    parts = re.split(r"^###\s*(DOCKERFILE|CI)\s*$", text, flags=re.MULTILINE)
    found = {}
    for i in range(1, len(parts) - 1, 2):
        found[parts[i]] = extract_code(parts[i + 1])
    dockerfile = found.get("DOCKERFILE") or DOCKERFILE
    ci = found.get("CI") or CI
    return dockerfile.strip() + "\n", ci.strip() + "\n"


def devops(s):
    out, t = llm.ask(SYSTEM, f"Spec:\n{s['spec']}\n\nCode:\n{s['code']}", agent="devops")
    dockerfile, ci = parse_sections(out)
    return {
        "dockerfile": dockerfile,
        "ci": ci,
        "tokens": s["tokens"] + t,
        "log": s["log"] + ["devops: Dockerfile and CI generated"],
    }