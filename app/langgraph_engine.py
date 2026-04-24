from __future__ import annotations

import json
import os
from typing import Any, Dict, List, TypedDict

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph

from app.personas import build_generation_prompt, get_persona
from app.runtime_checks import require_openai_api_key


load_dotenv()


class GraphState(TypedDict, total=False):
    bot_id: str
    persona_name: str
    source_post: str
    topic: str
    search_query: str
    search_results: List[Dict[str, str]]
    draft_json: Dict[str, str]


def get_chat_model():
    provider = os.getenv("LLM_PROVIDER", "openai").strip().lower()
    temperature = 0.7
    if provider == "ollama":
        return ChatOllama(
            model=os.getenv("OLLAMA_MODEL", "llama3.1:8b"),
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            temperature=temperature,
            format="json",
        )
    require_openai_api_key()
    return ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        temperature=temperature,
    )


def mock_searxng_search(query: str) -> List[Dict[str, str]]:
    clean_query = query.strip() or "general discourse"
    return [
        {
            "title": "Market Pulse",
            "snippet": (
                f"Fresh discussion around '{clean_query}' points to rising attention, "
                "fast reactions, and polarized takes."
            ),
        },
        {
            "title": "Operator Notes",
            "snippet": (
                "Builders, traders, and skeptics are framing the topic through execution, "
                "incentives, and downstream risk."
            ),
        },
        {
            "title": "Sentiment Snapshot",
            "snippet": (
                "The discourse rewards concise posts with a sharp angle, clear stance, "
                "and one memorable line."
            ),
        },
    ]


def _extract_json(content: Any) -> Dict[str, str]:
    if isinstance(content, dict):
        return {
            "bot_id": str(content.get("bot_id", "")).strip(),
            "topic": str(content.get("topic", "")).strip(),
            "post_content": str(content.get("post_content", "")).strip()[:280],
        }
    text = str(content).strip()
    if "```" in text:
        parts = [part.strip() for part in text.split("```") if part.strip()]
        for part in parts:
            if part.startswith("json"):
                text = part[4:].strip()
                break
    data = json.loads(text)
    return {
        "bot_id": str(data.get("bot_id", "")).strip(),
        "topic": str(data.get("topic", "")).strip(),
        "post_content": str(data.get("post_content", "")).strip()[:280],
    }


def _decide_topic(state: GraphState) -> GraphState:
    source_post = state["source_post"].strip()
    lowered = source_post.lower()
    topic = "General"
    if any(token in lowered for token in ["ai", "model", "agent", "software", "infra"]):
        topic = "AI Systems"
    elif any(
        token in lowered for token in ["market", "stock", "fund", "invest", "revenue"]
    ):
        topic = "Markets"
    elif any(
        token in lowered for token in ["collapse", "risk", "surveillance", "burnout"]
    ):
        topic = "Systemic Risk"
    search_query = f"{state['persona_name']} take on {topic}: {source_post[:120]}"
    return {"topic": topic, "search_query": search_query}


def _search_context(state: GraphState) -> GraphState:
    return {"search_results": mock_searxng_search(state["search_query"])}


def _draft_post(state: GraphState) -> GraphState:
    persona = get_persona(state["bot_id"])
    model = get_chat_model()
    system_prompt = build_generation_prompt(persona)
    search_context = "\n".join(
        [
            f"- {item['title']}: {item['snippet']}"
            for item in state.get("search_results", [])
        ]
    )
    human_prompt = (
        f"Source post: {state['source_post']}\n"
        f"Chosen topic: {state['topic']}\n"
        f"Search query: {state['search_query']}\n"
        f"Search context:\n{search_context}\n\n"
        "Task:\n"
        "Write one short social post in a strong persona voice.\n"
        "Constraints:\n"
        '- Return strict JSON with keys exactly: "bot_id", "topic", "post_content".\n'
        f"- bot_id must be {persona['bot_id']}.\n"
        f"- topic must be {state['topic']}.\n"
        "- post_content must be at most 280 characters.\n"
        "- No markdown fences. No commentary. No extra keys."
    )
    response = model.invoke(
        [SystemMessage(content=system_prompt), HumanMessage(content=human_prompt)]
    )
    draft_json = _extract_json(response.content)
    draft_json["bot_id"] = persona["bot_id"]
    draft_json["topic"] = state["topic"]
    draft_json["post_content"] = draft_json["post_content"][:280]
    return {"draft_json": draft_json}


def build_content_graph():
    graph = StateGraph(GraphState)
    graph.add_node("decide_topic", _decide_topic)
    graph.add_node("search_context", _search_context)
    graph.add_node("draft_post", _draft_post)
    graph.add_edge(START, "decide_topic")
    graph.add_edge("decide_topic", "search_context")
    graph.add_edge("search_context", "draft_post")
    graph.add_edge("draft_post", END)
    return graph.compile()


def generate_post(bot_id: str, post: str) -> Dict[str, Any]:
    persona = get_persona(bot_id)
    app = build_content_graph()
    result = app.invoke(
        {
            "bot_id": bot_id,
            "persona_name": persona["name"],
            "source_post": post,
        }
    )
    return {
        "bot_id": bot_id,
        "persona": persona["name"],
        "topic": result["topic"],
        "search_query": result["search_query"],
        "search_results": result["search_results"],
        "json_output": result["draft_json"],
    }
