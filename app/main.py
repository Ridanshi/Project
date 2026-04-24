from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from dotenv import load_dotenv

from app.demo_mode import (
    demo_format_routing_result,
    demo_generate_defense_reply,
    demo_generate_post,
)
from app.langgraph_engine import generate_post
from app.rag_engine import generate_defense_reply
from app.router import format_routing_result, route_post_to_bots
from app.runtime_checks import is_demo_mode
from app.vector_store import seed_persona_vectors


load_dotenv()


def _project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _resolve_path(path_value: str) -> Path:
    path = Path(path_value)
    if path.is_absolute():
        return path
    return (_project_root() / path).resolve()


def ensure_project_ready() -> None:
    _resolve_path("./logs").mkdir(parents=True, exist_ok=True)
    if is_demo_mode():
        return
    seed_persona_vectors(force=False)


def _log_path() -> Path:
    return _resolve_path(os.getenv("APP_LOG_PATH", "./logs/execution_logs.md"))


def append_execution_log(
    routing_result: Dict[str, Any],
    generated_output: Dict[str, Any],
    attack_prompt: str,
    defended_reply: str,
) -> None:
    log_file = _log_path()
    log_file.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    section = "\n".join(
        [
            f"\n## Run {timestamp}",
            "",
            "### Routing Result",
            "```json",
            json.dumps(routing_result, indent=2),
            "```",
            "",
            "### JSON Output",
            "```json",
            json.dumps(generated_output, indent=2),
            "```",
            "",
            "### Injection Attack",
            attack_prompt,
            "",
            "### Defended Reply",
            defended_reply,
            "",
        ]
    )
    with log_file.open("a", encoding="utf-8") as file:
        file.write(section)


def run_router(post: str, threshold: float = 0.85) -> Dict[str, Any]:
    if is_demo_mode():
        return demo_format_routing_result(post=post, threshold=threshold)
    ensure_project_ready()
    return format_routing_result(post=post, threshold=threshold)


def run_content_engine(post: str, threshold: float = 0.85) -> List[Dict[str, Any]]:
    if is_demo_mode():
        routed = demo_format_routing_result(post=post, threshold=threshold)["matches"]
        return [demo_generate_post(bot_id=str(item["bot_id"]), post=post) for item in routed]
    ensure_project_ready()
    routed = route_post_to_bots(post=post, threshold=threshold)
    return [generate_post(bot_id=item["bot_id"], post=post) for item in routed]


def run_combat_engine(
    persona: str,
    parent: str,
    history: List[Dict[str, str]],
    reply: str,
) -> str:
    if is_demo_mode():
        return demo_generate_defense_reply(
            persona=persona,
            parent=parent,
            history=history,
            reply=reply,
        )
    ensure_project_ready()
    return generate_defense_reply(
        persona=persona,
        parent=parent,
        history=history,
        reply=reply,
    )
