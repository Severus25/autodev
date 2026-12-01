from types import SimpleNamespace

import pytest

from autodev import llm
from autodev.config import settings


def test_ask_returns_text_and_tokens(monkeypatch):
    class Fake:
        def invoke(self, messages):
            return SimpleNamespace(content="hi", usage_metadata={"total_tokens": 7})

    monkeypatch.setattr(llm, "get_llm", lambda model: Fake())
    monkeypatch.setattr(settings, "min_interval", 0)
    assert llm.ask("s", "u") == ("hi", 7)


def test_missing_usage_defaults_to_zero(monkeypatch):
    class Fake:
        def invoke(self, messages):
            return SimpleNamespace(content=[{"text": "a"}, "b"], usage_metadata=None)

    monkeypatch.setattr(llm, "get_llm", lambda model: Fake())
    monkeypatch.setattr(settings, "min_interval", 0)
    assert llm.ask("s", "u") == ("ab", 0)


def test_model_not_found_is_not_retried(monkeypatch):
    calls = {"n": 0}

    class Fake:
        def invoke(self, messages):
            calls["n"] += 1
            raise RuntimeError("model 'x' not found, try pulling it first")

    monkeypatch.setattr(llm, "get_llm", lambda model: Fake())
    monkeypatch.setattr(settings, "min_interval", 0)
    with pytest.raises(RuntimeError):
        llm.ask("s", "u")
    assert calls["n"] == 1


def test_transient_error_is_retried(monkeypatch):
    calls = {"n": 0}

    class Fake:
        def invoke(self, messages):
            calls["n"] += 1
            if calls["n"] < 3:
                raise RuntimeError("connection reset")
            return SimpleNamespace(content="ok", usage_metadata={"total_tokens": 1})

    monkeypatch.setattr(llm, "get_llm", lambda model: Fake())
    monkeypatch.setattr(settings, "min_interval", 0)
    monkeypatch.setattr(settings, "backoff", 0)
    monkeypatch.setattr(settings, "llm_retries", 2)
    assert llm.ask("s", "u") == ("ok", 1)
    assert calls["n"] == 3