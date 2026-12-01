from autodev.utils.code_extract import extract_code


def test_fenced():
    assert extract_code("hi\n```python\nx = 1\n```\nbye") == "x = 1"


def test_plain():
    assert extract_code("x = 1") == "x = 1"


def test_unclosed():
    assert extract_code("```python\nx = 1\ny = 2") == "x = 1\ny = 2"


def test_first_block_only():
    assert extract_code("```py\na\n```\n```py\nb\n```") == "a"


def test_no_language():
    assert extract_code("```\nx\n```") == "x"