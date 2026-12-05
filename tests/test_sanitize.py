from autodev.utils.sanitize import sanitize_solution, sanitize_tests, strip_implementation


def test_tests_with_embedded_impl_get_import():
    code = "def slugify(t):\n    return t\n\n\ndef test_a():\n    assert slugify('a') == 'a'\n"
    out = sanitize_tests(code)
    assert "from solution import *" in out
    assert "def slugify" not in out
    assert "def test_a" in out


def test_tests_with_import_unchanged():
    code = "from solution import f\n\n\ndef helper():\n    return 1\n\n\ndef test_a():\n    assert f() == helper()\n"
    assert sanitize_tests(code) == code


def test_tests_syntax_error_unchanged():
    assert sanitize_tests("def (") == "def ("


def test_solution_strips_tests_and_main():
    code = "def f():\n    return 1\n\n\ndef test_f():\n    assert f() == 1\n\n\nif __name__ == '__main__':\n    test_f()\n"
    out = sanitize_solution(code)
    assert "def f" in out
    assert "test_f" not in out
    assert "__main__" not in out
    assert "assert" not in out


def test_solution_strips_top_level_assert():
    out = sanitize_solution("def f():\n    return 1\n\nassert f() == 1\n")
    assert "assert" not in out


def test_solution_keeps_asserts_inside_functions():
    out = sanitize_solution("def f(x):\n    assert x > 0\n    return x\n")
    assert "assert x > 0" in out


def test_solution_all_stripped_falls_back():
    code = "def test_a():\n    pass\n"
    assert sanitize_solution(code) == code

def test_missing_pytest_import_added():
    code = "from solution import f\n\n\ndef test_a():\n    with pytest.raises(TypeError):\n        f(1)\n"
    out = sanitize_tests(code)
    assert out.startswith("import pytest")
    assert "from solution import f" in out


def test_existing_pytest_import_unchanged():
    code = (
        "import pytest\nfrom solution import f\n\n\n"
        "def test_a():\n    with pytest.raises(TypeError):\n        f(1)\n"
    )
    assert sanitize_tests(code) == code


def test_strip_implementation_keeps_signature_and_examples():
    spec = (
        "### Signature\n```python\ndef f(x):\n    \"\"\"doc\"\"\"\n```\n"
        "### Example\n```python\nprint(f(1))\n```\n"
        "### Implementation\n```python\ndef f(x):\n    return x\n```\nThis is fine.\n"
    )
    out = strip_implementation(spec)
    assert "def f(x):" in out
    assert "print(f(1))" in out
    assert "return x" not in out
    assert "Implementation" not in out


def test_strip_implementation_removes_stray_impl_block():
    spec = "Rules here.\n```python\ndef g(x):\n    return x + 1\n```\nMore rules.\n"
    out = strip_implementation(spec)
    assert "return x + 1" not in out
    assert "Rules here." in out
    assert "More rules." in out