from __future__ import annotations

import os


DEMO_MODE_BANNER = "Demo Mode: Running without API key. Outputs are simulated."
OPENAI_API_KEY_WARNING = (
    "OpenAI API key not found. Please add it in .env to enable AI features."
)


def is_demo_mode() -> bool:
    return not os.getenv("OPENAI_API_KEY")


def has_openai_api_key() -> bool:
    return bool(os.getenv("OPENAI_API_KEY", "").strip())


def require_openai_api_key() -> None:
    if not has_openai_api_key():
        raise RuntimeError(OPENAI_API_KEY_WARNING)
