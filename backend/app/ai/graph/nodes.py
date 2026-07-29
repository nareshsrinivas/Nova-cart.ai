import logging

from app.ai.citations.citation import build_citations, score_confidence
from app.ai.embeddings.gemini_embeddings import embed_query
from app.ai.graph.state import AgentState
from app.ai.llm.gemini_llm import generate_answer
from app.core.config import settings
from app.database import qdrant_client

logger = logging.getLogger("novacart")


def node_validate_query(state: AgentState) -> AgentState:
    if not state.question or len(state.question.strip()) < 3:
        raise ValueError("Question is too short to answer meaningfully.")
    return state


def node_retrieve(state: AgentState) -> AgentState:
    query_vector = embed_query(state.question)
    results = qdrant_client.search(
        query_vector=query_vector,
        top_k=settings.top_k,
        metadata_filter=state.metadata_filter,
    )
    state.retrieved_chunks = [
        {
            "document": r.payload.get("filename"),
            "chunk_id": r.payload.get("chunk_id"),
            "snippet": r.payload.get("text", ""),
            "score": r.score,
            "department": r.payload.get("department"),
        }
        for r in results
    ]
    logger.info("retrieval complete", extra={"step": "retrieve"})
    return state


def node_metadata_filter(state: AgentState) -> AgentState:
    # Qdrant already applied the hard filter (if any) during search; this node
    # is where you'd add soft re-ranking/business-rule filtering on top.
    state.filtered_chunks = state.retrieved_chunks
    return state


def node_evidence_validation(state: AgentState) -> AgentState:
    # Drop near-duplicate / low-score chunks; rank by score descending.
    seen_snippets = set()
    ranked = []
    for chunk in sorted(state.filtered_chunks, key=lambda c: c["score"], reverse=True):
        key = chunk["snippet"][:80]
        if key in seen_snippets:
            continue
        seen_snippets.add(key)
        ranked.append(chunk)
    state.evidence = ranked
    return state


def node_generate_response(state: AgentState) -> AgentState:
    state.answer = generate_answer(state.question, state.evidence)
    return state


def node_attach_citations(state: AgentState) -> AgentState:
    state.citations = build_citations(state.evidence)
    state.confidence, state.missing_evidence = score_confidence(state.evidence)
    return state
