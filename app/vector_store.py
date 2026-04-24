from __future__ import annotations

import os
from typing import Dict, List

from dotenv import load_dotenv
from langchain_core.embeddings import Embeddings
from langchain_community.vectorstores import FAISS
from langchain_community.vectorstores.utils import DistanceStrategy
from langchain_ollama import OllamaEmbeddings
from langchain_openai import OpenAIEmbeddings

from app.personas import get_personas
from app.runtime_checks import require_openai_api_key


load_dotenv()

_VECTOR_STORE: FAISS | None = None


def get_embedding_model() -> Embeddings:
    provider = os.getenv("EMBEDDING_PROVIDER", "openai").strip().lower()
    if provider == "ollama":
        return OllamaEmbeddings(
            model=os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text"),
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        )
    require_openai_api_key()
    return OpenAIEmbeddings(
        model=os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
    )


def get_vector_store() -> FAISS | None:
    return _VECTOR_STORE


def _build_persona_payload() -> List[Dict[str, object]]:
    payload: List[Dict[str, object]] = []
    for persona in get_personas():
        content = "\n".join(
            [
                persona["name"],
                persona["description"],
                persona["tone"],
                persona["style_guide"],
                persona["routing_seed_text"],
            ]
        )
        payload.append(
            {
                "id": persona["bot_id"],
                "text": content,
                "metadata": {
                    "bot_id": persona["bot_id"],
                    "name": persona["name"],
                    "description": persona["description"],
                    "tone": persona["tone"],
                },
            }
        )
    return payload


def _build_vector_store() -> FAISS:
    payload = _build_persona_payload()
    return FAISS.from_texts(
        texts=[str(item["text"]) for item in payload],
        embedding=get_embedding_model(),
        metadatas=[dict(item["metadata"]) for item in payload],
        ids=[str(item["id"]) for item in payload],
        normalize_L2=True,
        distance_strategy=DistanceStrategy.COSINE,
    )


def seed_persona_vectors(force: bool = False) -> FAISS:
    global _VECTOR_STORE
    if _VECTOR_STORE is not None and not force:
        return _VECTOR_STORE
    _VECTOR_STORE = _build_vector_store()
    return _VECTOR_STORE


def similarity_search_with_scores(query: str, k: int = 3) -> List[Dict[str, object]]:
    vector_store = seed_persona_vectors(force=False)
    matches = vector_store.similarity_search_with_relevance_scores(query=query, k=k)
    results: List[Dict[str, object]] = []
    for document, score in matches:
        results.append(
            {
                "bot_id": document.metadata["bot_id"],
                "name": document.metadata["name"],
                "description": document.metadata["description"],
                "tone": document.metadata["tone"],
                "score": float(score),
            }
        )
    return results
