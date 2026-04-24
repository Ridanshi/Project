from __future__ import annotations

from typing import Dict, List

from app.personas import get_persona
from app.vector_store import seed_persona_vectors, similarity_search_with_scores


def route_post_to_bots(post: str, threshold: float = 0.85) -> List[Dict[str, object]]:
    seed_persona_vectors(force=False)
    matches = similarity_search_with_scores(query=post, k=3)
    routed_bots: List[Dict[str, object]] = []
    for match in matches:
        if match["score"] < threshold:
            continue
        persona = get_persona(str(match["bot_id"]))
        routed_bots.append(
            {
                "bot_id": persona["bot_id"],
                "name": persona["name"],
                "description": persona["description"],
                "tone": persona["tone"],
                "score": round(float(match["score"]), 4),
            }
        )
    return routed_bots


def format_routing_result(post: str, threshold: float = 0.85) -> Dict[str, object]:
    return {
        "post": post,
        "threshold": threshold,
        "matches": route_post_to_bots(post=post, threshold=threshold),
    }
