from dataclasses import dataclass, field


@dataclass
class AgentState:
    question: str
    metadata_filter: dict | None = None
    retrieved_chunks: list = field(default_factory=list)
    filtered_chunks: list = field(default_factory=list)
    evidence: list = field(default_factory=list)
    answer: str = ""
    citations: list = field(default_factory=list)
    confidence: float = 0.0
    missing_evidence: bool = False
