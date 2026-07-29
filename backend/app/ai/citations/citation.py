def build_citations(evidence: list[dict]) -> list[dict]:
    return [
        {"document": item["document"], "chunk_id": item["chunk_id"], "snippet": item["snippet"][:200]}
        for item in evidence
    ]


def score_confidence(evidence: list[dict], distinct_doc_types_required: int = 2) -> tuple[float, bool]:
    """
    Very simple heuristic confidence score for the MVP:
    - More distinct source documents + higher average retrieval score => higher confidence.
    - Flags missing_evidence=True if fewer than `distinct_doc_types_required` distinct
      documents were found, since the brief expects multi-hop reasoning.
    Swap this for an LLM-graded or eval-set-calibrated score later (see Future Roadmap).
    """
    if not evidence:
        return 0.0, True

    distinct_docs = len({item["document"] for item in evidence})
    avg_score = sum(item.get("score", 0.7) for item in evidence) / len(evidence)
    confidence = min(0.99, round(avg_score * min(1.0, distinct_docs / distinct_doc_types_required), 2))
    missing_evidence = distinct_docs < distinct_doc_types_required
    return confidence, missing_evidence
