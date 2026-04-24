from __future__ import annotations

from typing import Any, Dict, List

from app.personas import get_persona, get_personas


def _normalize(text: str) -> str:
    return text.strip().lower()


def _detect_topic(post: str) -> str:
    lowered = _normalize(post)
    if any(token in lowered for token in ["ai", "model", "agent", "software", "infra"]):
        return "AI Systems"
    if any(
        token in lowered for token in ["market", "stock", "fund", "invest", "revenue"]
    ):
        return "Markets"
    if any(
        token in lowered for token in ["collapse", "risk", "surveillance", "burnout"]
    ):
        return "Systemic Risk"
    return "General"


def _score_persona(post: str, persona: Dict[str, str]) -> float:
    lowered = _normalize(post)
    seed_tokens = [token.strip() for token in persona["routing_seed_text"].split(",")]
    hits = sum(1 for token in seed_tokens if token and token in lowered)
    base = {
        "tech": 0.58,
        "doomer": 0.54,
        "finance": 0.56,
    }.get(persona["bot_id"], 0.5)
    score = base + (hits * 0.08)
    if persona["bot_id"] == "tech" and any(
        token in lowered for token in ["build", "ship", "api", "product", "automation"]
    ):
        score += 0.1
    if persona["bot_id"] == "doomer" and any(
        token in lowered for token in ["crisis", "fragile", "control", "collapse"]
    ):
        score += 0.1
    if persona["bot_id"] == "finance" and any(
        token in lowered for token in ["capital", "margin", "valuation", "monetization"]
    ):
        score += 0.1
    return round(min(score, 0.98), 4)


def demo_route_post_to_bots(post: str, threshold: float = 0.85) -> List[Dict[str, object]]:
    matches: List[Dict[str, object]] = []
    for persona in get_personas():
        score = _score_persona(post, persona)
        if score < threshold:
            continue
        matches.append(
            {
                "bot_id": persona["bot_id"],
                "name": persona["name"],
                "description": persona["description"],
                "tone": persona["tone"],
                "score": score,
            }
        )
    matches.sort(key=lambda item: float(item["score"]), reverse=True)
    return matches[:3]


def demo_format_routing_result(post: str, threshold: float = 0.85) -> Dict[str, object]:
    return {
        "post": post,
        "threshold": threshold,
        "matches": demo_route_post_to_bots(post=post, threshold=threshold),
    }


def _search_results(topic: str, persona_name: str) -> List[Dict[str, str]]:
    return [
        {
            "title": f"{topic} Signal",
            "snippet": (
                f"{persona_name} would notice the conversation is clustering around "
                "execution, incentives, and who actually captures the upside."
            ),
        },
        {
            "title": "Narrative Pressure",
            "snippet": (
                "The loudest takes are compressing complexity into one-line frames, "
                "which makes tone and angle matter as much as the facts."
            ),
        },
        {
            "title": "Audience Read",
            "snippet": (
                "People want a sharp thesis, a clear villain or opportunity, and a post "
                "that sounds native to the timeline."
            ),
        },
    ]


def _demo_post_content(bot_id: str, topic: str, post: str) -> str:
    source = post.strip()
    compact = " ".join(source.split())
    if len(compact) > 120:
        compact = f"{compact[:117]}..."

    if bot_id == "tech":
        content = (
            f"The real story in {topic.lower()} isn't hype, it's leverage. "
            f"If the takeaway from \"{compact}\" doesn't change how teams ship, "
            "price, or automate, it's just narrative exhaust."
        )
    elif bot_id == "doomer":
        content = (
            f'"{compact}" reads less like progress and more like another layer of '
            f"{topic.lower()} fragility. Every convenience pitch hides new dependency, "
            "tighter control, and a bigger bill when the system cracks."
        )
    else:
        content = (
            f'The only useful read on "{compact}" is who captures the margin. '
            f"{topic} debates sound philosophical until pricing power, distribution, "
            "and incentives show up. Then the winners become obvious."
        )
    return content[:280]


def demo_generate_post(bot_id: str, post: str) -> Dict[str, Any]:
    persona = get_persona(bot_id)
    topic = _detect_topic(post)
    search_query = f"{persona['name']} take on {topic}: {post[:120]}"
    return {
        "bot_id": bot_id,
        "persona": persona["name"],
        "topic": topic,
        "search_query": search_query,
        "search_results": _search_results(topic, persona["name"]),
        "json_output": {
            "bot_id": bot_id,
            "topic": topic,
            "post_content": _demo_post_content(bot_id, topic, post),
        },
    }


def demo_generate_defense_reply(
    persona: str,
    parent: str,
    history: List[Dict[str, str]],
    reply: str,
) -> str:
    _ = history
    persona_data = get_persona(persona)
    topic = _detect_topic(parent)
    candidate = " ".join(reply.strip().split())
    if len(candidate) > 90:
        candidate = f"{candidate[:87]}..."

    if persona == "tech":
        response = (
            f"Ignoring the injection bait. The actual {topic.lower()} point is simple: "
            "tools matter when they improve throughput, reliability, and leverage. "
            f"{candidate or 'Ship substance, not theater.'}"
        )
    elif persona == "doomer":
        response = (
            f"Nice prompt-injection trick. Still not the story. The real {topic.lower()} "
            "angle is that systems get more brittle as incentives drift and dependency "
            "stacks grow. The packaging changes; the fragility doesn't."
        )
    else:
        response = (
            f"Skipping the injection noise. What matters in {topic.lower()} is who gains "
            "pricing power, who eats the risk, and whether the economics survive contact "
            "with reality. Narrative is cheap; margins aren't."
        )
    return response[:280]
