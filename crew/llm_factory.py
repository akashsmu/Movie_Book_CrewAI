"""Provider-agnostic LLM construction (OpenAI, Anthropic Claude, Google Gemini)."""

import os
import threading
from dataclasses import dataclass
from typing import Dict, Optional

from crewai import LLM

PROVIDERS: Dict[str, Dict[str, str]] = {
    "OpenAI": {
        "prefix": "openai",
        "env": "OPENAI_API_KEY",
        "fast": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        "strong": os.getenv("EDITOR_OPENAI_MODEL", "gpt-4o"),
        "placeholder": "sk-...",
    },
    "Anthropic (Claude)": {
        "prefix": "anthropic",
        "env": "ANTHROPIC_API_KEY",
        "fast": "claude-haiku-5-5",
        "strong": "claude-sonnet-5-5",
        "placeholder": "sk-ant-...",
    },
    "Google (Gemini)": {
        "prefix": "gemini",
        "env": "GEMINI_API_KEY",
        "fast": "gemini-2.5-flash",
        "strong": "gemini-2.5-pro",
        "placeholder": "AIza...",
    },
}

DEFAULT_PROVIDER = "OpenAI"


@dataclass(frozen=True)
class LLMSettings:
    provider: str
    api_key: str
    model: str
    editor_model: str


def resolve_api_key(provider: str, typed_key: Optional[str]) -> str:
    """Key typed in the UI wins; otherwise fall back to the provider's env var."""
    return (typed_key or "").strip() or os.getenv(PROVIDERS[provider]["env"], "").strip()


_ENV_LOCK = threading.Lock()


def build_llm(settings: LLMSettings, model: str, timeout: int = 60) -> LLM:
    cfg = PROVIDERS[settings.provider]
    kwargs = dict(
        model=f"{cfg['prefix']}/{model}",
        temperature=float(os.getenv("OPENAI_TEMPERATURE", "0.2")),
        api_key=settings.api_key,
        timeout=timeout,
        max_retries=2,
    )
    # crewai's Anthropic provider ignores the api_key argument and only reads the
    # env var at construction. Set it just for that moment so keys never leak
    # between Streamlit sessions; the client keeps its own copy afterwards.
    env_name = cfg["env"]
    with _ENV_LOCK:
        previous = os.environ.get(env_name)
        os.environ[env_name] = settings.api_key
        try:
            return LLM(**kwargs)
        finally:
            if previous is None:
                os.environ.pop(env_name, None)
            else:
                os.environ[env_name] = previous
