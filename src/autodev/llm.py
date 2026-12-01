import threading
import time
from functools import lru_cache

from langchain_ollama import ChatOllama

from autodev.config import settings

PERMANENT = ("not found",)

_lock = threading.Lock()
_last = [0.0]


def _throttle():
    with _lock:
        wait = settings.min_interval - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()


@lru_cache(maxsize=8)
def get_llm(model):
    return ChatOllama(
        model=model,
        temperature=settings.temperature,
        base_url=settings.ollama_url,
        num_ctx=settings.num_ctx,
        client_kwargs={"timeout": settings.llm_timeout},
    )


def _text(msg):
    content = msg.content
    if isinstance(content, list):
        return "".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in content)
    return content or ""


def estimate_cost(tokens):
    return tokens * settings.cost_per_1m / 1_000_000


def ask(system, user, agent="", model=None):
    model = model or settings.model
    last = None
    for attempt in range(settings.llm_retries + 1):
        _throttle()
        try:
            msg = get_llm(model).invoke([("system", system), ("human", user)])
            usage = getattr(msg, "usage_metadata", None) or {}
            return _text(msg), int(usage.get("total_tokens", 0))
        except Exception as exc:
            last = exc
            if any(p in str(exc).lower() for p in PERMANENT):
                break
            if attempt < settings.llm_retries:
                time.sleep(settings.backoff * (2**attempt))
    raise RuntimeError(
        f"LLM call failed ({agent}): {last}. Check that Ollama is running and `ollama list` shows '{model}'."
    )