import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


def _int(name, default):
    return int(os.getenv(name, default))


def _float(name, default):
    return float(os.getenv(name, default))


@dataclass
class Settings:
    model: str = field(default_factory=lambda: os.getenv("MODEL", "qwen2.5-coder:3b"))
    ollama_url: str = field(default_factory=lambda: os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"))
    num_ctx: int = field(default_factory=lambda: _int("NUM_CTX", 8192))
    llm_timeout: int = field(default_factory=lambda: _int("LLM_TIMEOUT", 600))
    temperature: float = field(default_factory=lambda: _float("TEMPERATURE", 0.2))
    max_iters: int = field(default_factory=lambda: _int("MAX_ITERS", 5))
    sandbox: str = field(default_factory=lambda: os.getenv("SANDBOX", "subprocess").lower())
    test_timeout: int = field(default_factory=lambda: _int("TEST_TIMEOUT", 60))
    min_interval: float = field(default_factory=lambda: _float("LLM_MIN_INTERVAL", 0))
    llm_retries: int = field(default_factory=lambda: _int("LLM_RETRIES", 2))
    backoff: float = field(default_factory=lambda: _float("LLM_BACKOFF", 2))
    cost_per_1m: float = field(default_factory=lambda: _float("COST_PER_1M_TOKENS", 0))
    db_path: str = field(default_factory=lambda: os.getenv("DB_PATH", "data/autodev.db"))
    output_dir: str = field(default_factory=lambda: os.getenv("OUTPUT_DIR", "output"))


settings = Settings()