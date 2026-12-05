TASKS = [
    {
        "id": "lru_cache",
        "prompt": "Implement class LRUCache(capacity) with get(key) returning -1 if the key is missing and put(key, value) that evicts the least recently used key when over capacity. Both get and put count as a use. Module: solution.py",
        "hidden": """
from solution import LRUCache


def test_eviction():
    c = LRUCache(2)
    c.put(1, 1)
    c.put(2, 2)
    assert c.get(1) == 1
    c.put(3, 3)
    assert c.get(2) == -1
    c.put(4, 4)
    assert c.get(1) == -1
    assert c.get(3) == 3
    assert c.get(4) == 4


def test_update():
    c = LRUCache(1)
    c.put(1, 1)
    c.put(1, 5)
    assert c.get(1) == 5
""",
    },
    {
        "id": "parentheses",
        "prompt": "Implement function is_valid_parentheses(s: str) -> bool for strings of the characters ()[]{} . Module: solution.py",
        "hidden": """
from solution import is_valid_parentheses as f


def test_all():
    assert f("") is True
    assert f("()[]{}") is True
    assert f("([{}])") is True
    assert f("(]") is False
    assert f("(") is False
    assert f("([)]") is False
""",
    },
    {
        "id": "merge_intervals",
        "prompt": "Implement function merge_intervals(intervals: list[list[int]]) -> list[list[int]] that merges overlapping and touching intervals and returns them sorted by start. Module: solution.py",
        "hidden": """
from solution import merge_intervals as m


def test_all():
    assert m([]) == []
    assert m([[1, 3], [2, 6], [8, 10], [15, 18]]) == [[1, 6], [8, 10], [15, 18]]
    assert m([[1, 4], [4, 5]]) == [[1, 5]]
    assert m([[5, 6], [1, 2]]) == [[1, 2], [5, 6]]
    assert m([[1, 10], [2, 3]]) == [[1, 10]]
""",
    },
    {
        "id": "roman",
        "prompt": "Implement function roman_to_int(s: str) -> int for valid roman numerals up to 3999. Module: solution.py",
        "hidden": """
from solution import roman_to_int as r


def test_all():
    assert r("III") == 3
    assert r("IV") == 4
    assert r("IX") == 9
    assert r("LVIII") == 58
    assert r("MCMXCIV") == 1994
    assert r("MMMCMXCIX") == 3999
""",
    },
    {
        "id": "rate_limiter",
        "prompt": "Implement class SlidingWindowRateLimiter(limit, window) with method allow(key, now) -> bool where now is a float timestamp in seconds. A call is allowed if fewer than `limit` previously allowed calls for that key have a timestamp t with t > now - window. Only allowed calls are recorded. Keys are independent. Module: solution.py",
        "hidden": """
from solution import SlidingWindowRateLimiter as R


def test_window():
    r = R(2, 10)
    assert r.allow("a", 0) is True
    assert r.allow("a", 1) is True
    assert r.allow("a", 2) is False
    assert r.allow("b", 2) is True
    assert r.allow("a", 10) is True
    assert r.allow("a", 10.5) is False
""",
    },
    {
        "id": "flatten",
        "prompt": "Implement function flatten(items) that takes an arbitrarily nested list of integers and returns a flat list preserving order. Module: solution.py",
        "hidden": """
from solution import flatten


def test_all():
    assert flatten([]) == []
    assert flatten([1, [2, [3, [4]]], 5]) == [1, 2, 3, 4, 5]
    assert flatten([[], [[]]]) == []
    assert flatten([[1], 2, [[3]]]) == [1, 2, 3]
""",
    },
    {
        "id": "lcp",
        "prompt": "Implement function longest_common_prefix(strs: list[str]) -> str; return an empty string for an empty list. Module: solution.py",
        "hidden": """
from solution import longest_common_prefix as f


def test_all():
    assert f([]) == ""
    assert f(["flower", "flow", "flight"]) == "fl"
    assert f(["dog", "car"]) == ""
    assert f(["a"]) == "a"
    assert f(["", "b"]) == ""
""",
    },
    {
        "id": "fizzbuzz",
        "prompt": "Implement function fizzbuzz(n: int) -> list[str] returning strings for 1..n where multiples of 3 are 'Fizz', multiples of 5 are 'Buzz', multiples of both are 'FizzBuzz', otherwise the number as a string. n == 0 returns []. Negative n raises ValueError. Module: solution.py",
        "hidden": """
import pytest
from solution import fizzbuzz


def test_all():
    assert fizzbuzz(0) == []
    assert fizzbuzz(5) == ["1", "2", "Fizz", "4", "Buzz"]
    assert fizzbuzz(15)[-1] == "FizzBuzz"
    assert len(fizzbuzz(15)) == 15
    with pytest.raises(ValueError):
        fizzbuzz(-1)
""",
    },
    {
        "id": "parse_duration",
        "prompt": "Implement function parse_duration(s: str) -> int returning total seconds for strings made of number+unit parts with units d, h, m, s (for example '1h30m'). Raise ValueError for an empty string, an unknown unit, a number without a unit, or any other malformed input. Module: solution.py",
        "hidden": """
import pytest
from solution import parse_duration as p


def test_valid():
    assert p("1h30m") == 5400
    assert p("45s") == 45
    assert p("2d") == 172800
    assert p("1h1m1s") == 3661


@pytest.mark.parametrize("bad", ["", "abc", "10x", "90"])
def test_invalid(bad):
    with pytest.raises(ValueError):
        p(bad)
""",
    },
    {
        "id": "min_stack",
        "prompt": "Implement class MinStack with push(x), pop() (removes and returns the top), top(), and get_min(), all O(1). pop, top and get_min on an empty stack raise IndexError. Module: solution.py",
        "hidden": """
import pytest
from solution import MinStack


def test_ops():
    s = MinStack()
    s.push(3)
    s.push(1)
    s.push(2)
    assert s.get_min() == 1
    assert s.top() == 2
    assert s.pop() == 2
    assert s.get_min() == 1
    assert s.pop() == 1
    assert s.get_min() == 3


def test_empty():
    s = MinStack()
    for call in (s.pop, s.top, s.get_min):
        with pytest.raises(IndexError):
            call()
""",
    },
    {
        "id": "word_frequency",
        "prompt": "Implement function word_frequency(text: str) -> dict where words are maximal runs of ASCII letters, case-insensitive, and keys are lowercase words mapped to counts. Module: solution.py",
        "hidden": """
from solution import word_frequency as w


def test_all():
    assert w("The the, THE cat.") == {"the": 3, "cat": 1}
    assert w("") == {}
    assert w("a1b") == {"a": 1, "b": 1}
""",
    },
    {
        "id": "rpn",
        "prompt": "Implement function evaluate_rpn(tokens: list[str]) -> int for operators + - * / where division truncates toward zero. Module: solution.py",
        "hidden": """
from solution import evaluate_rpn as e


def test_all():
    assert e(["2", "1", "+", "3", "*"]) == 9
    assert e(["4", "13", "5", "/", "+"]) == 6
    assert e(["10", "6", "9", "3", "+", "-11", "*", "/", "*", "17", "+", "5", "+"]) == 22
    assert e(["7", "-2", "/"]) == -3
""",
    },
    {
        "id": "palindrome",
        "prompt": "Implement function is_palindrome(s: str) -> bool that considers only alphanumeric characters and ignores case. An empty string is a palindrome. Module: solution.py",
        "hidden": """
from solution import is_palindrome as p


def test_all():
    assert p("A man, a plan, a canal: Panama") is True
    assert p("race a car") is False
    assert p("") is True
    assert p("0P") is False
""",
    },
]