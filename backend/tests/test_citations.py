from app.ai.citations.citation import build_citations, score_confidence


def test_score_confidence_no_evidence():
    confidence, missing = score_confidence([])
    assert confidence == 0.0
    assert missing is True


def test_score_confidence_multi_source():
    evidence = [
        {"document": "refunds.csv", "chunk_id": "chunk-01", "snippet": "x", "score": 0.9},
        {"document": "warehouse.csv", "chunk_id": "chunk-02", "snippet": "y", "score": 0.85},
    ]
    confidence, missing = score_confidence(evidence, distinct_doc_types_required=2)
    assert missing is False
    assert 0 < confidence <= 1


def test_build_citations_truncates_snippet():
    long_snippet = "x" * 500
    evidence = [{"document": "d.csv", "chunk_id": "chunk-01", "snippet": long_snippet}]
    citations = build_citations(evidence)
    assert len(citations[0]["snippet"]) == 200
