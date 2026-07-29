from app.ai.graph.nodes import (
    node_attach_citations,
    node_evidence_validation,
    node_generate_response,
    node_metadata_filter,
    node_retrieve,
    node_validate_query,
)
from app.ai.graph.state import AgentState

# Sequential pipeline mirroring the PRD's LangGraph workflow:
# validate -> retrieve -> filter -> validate evidence -> generate -> cite.
# Each node takes and returns an AgentState, so swapping this for a real
# `langgraph.StateGraph` later just means registering these same functions
# as nodes with conditional edges instead of a plain list.
PIPELINE = [
    node_validate_query,
    node_retrieve,
    node_metadata_filter,
    node_evidence_validation,
    node_generate_response,
    node_attach_citations,
]


def run_agent(question: str, metadata_filter: dict | None = None) -> AgentState:
    state = AgentState(question=question, metadata_filter=metadata_filter)
    for node in PIPELINE:
        state = node(state)
    return state
