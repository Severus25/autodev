import pytest

from autodev.sandbox.subprocess_runner import SubprocessRunner
from eval.tasks import TASKS

REFERENCE = {
    "lru_cache": """
from collections import OrderedDict


class LRUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.data = OrderedDict()

    def get(self, key):
        if key not in self.data:
            return -1
        self.data.move_to_end(key)
        return self.data[key]

    def put(self, key, value):
        if key in self.data:
            self.data.move_to_end(key)
        self.data[key] = value
        if len(self.data) > self.capacity:
            self.data.popitem(last=False)
""",
    "parse_duration": """
import re

UNITS = {"d": 86400, "h": 3600, "m": 60, "s": 1}


def parse_duration(s):
    if not isinstance(s, str) or not re.fullmatch(r"(\\d+[dhms])+", s):
        raise ValueError("invalid duration")
    return sum(int(n) * UNITS[u] for n, u in re.findall(r"(\\d+)([dhms])", s))
""",
    "word_frequency": """
import re
from collections import Counter


def word_frequency(text):
    return dict(Counter(re.findall(r"[a-z]+", text.lower())))
""",
    "rpn": """
OPS = {"+", "-", "*", "/"}


def evaluate_rpn(tokens):
    stack = []
    for t in tokens:
        if t in OPS:
            b = stack.pop()
            a = stack.pop()
            if t == "+":
                stack.append(a + b)
            elif t == "-":
                stack.append(a - b)
            elif t == "*":
                stack.append(a * b)
            else:
                stack.append(int(a / b))
        else:
            stack.append(int(t))
    return stack[0]
""",
}

HIDDEN = {t["id"]: t["hidden"] for t in TASKS}


@pytest.mark.parametrize("task_id", sorted(REFERENCE))
def test_hidden_tests_accept_reference_solution(task_id):
    ok, out = SubprocessRunner(timeout=30).run(REFERENCE[task_id], HIDDEN[task_id])
    assert ok, out