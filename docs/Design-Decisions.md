# Design Decisions

## Why this stack

React + FastAPI + PostgreSQL + Qdrant was a fixed constraint for this build. Within
that, the notable choices were:

- **Gemini over OpenAI** for both embeddings (`text-embedding-004`) and reasoning
  (`gemini-2.5-flash`), since that's the provider key available for this assessment.
  This is a one-file swap (`backend/app/ai/embeddings/` and `backend/app/ai/llm/`) if a
  different provider is preferred later — the rest of the pipeline is provider-agnostic.
- **A custom sequential agent state-machine instead of the literal `langgraph` package.**
  The PRD's HLD specifies LangGraph nodes (Planner → Retriever → Reasoning → Citation →
  Response). I implemented the same node contract (`AgentState` dataclass +
  `validate → retrieve → filter → validate_evidence → generate → cite`) as plain Python
  functions rather than pulling in the full `langgraph`/`langchain` dependency tree. This
  keeps the reasoning path fully debuggable and dependency-light for a 36-hour build,
  while staying a drop-in swap: each node function could become a `langgraph.StateGraph`
  node with conditional edges without touching its internal logic.
- **SQLAlchemy 2.0 async + `asyncpg`** rather than a sync ORM, so the FastAPI event loop
  isn't blocked on DB I/O while embedding/LLM calls are in flight elsewhere in the request.
- **Qdrant over pgvector-in-Postgres**, even though it means a 4th container, because the
  brief calls out metadata-filtered search as a requirement, and Qdrant's payload filtering
  (department/warehouse/supplier/month) is more direct to reason about and demo than
  building equivalent filtering in SQL alongside vector similarity.

## Chunking strategy

Character-based sliding window, size 1000 / overlap 200, matching the PRD's own spec.
For this dataset (short CSV rows and a handful of paragraphs), a smarter
sentence/structure-aware splitter would over-engineer the assessment; the trade-off is
noted as future work if the dataset grows to longer free-text documents (e.g. long
support-ticket transcripts) where mid-sentence cuts would hurt retrieval quality more.

## Retrieval and evidence validation

Top-k semantic search (k=6 by default) with an optional hard metadata filter applied at
the Qdrant query level (not post-filtered in Python), so filtering doesn't waste retrieval
budget on excluded documents. Evidence validation then dedupes near-identical snippets
(the planted duplicate refund record is a direct test of this) and ranks by similarity
score before handing evidence to the LLM.

## Confidence scoring

Confidence is a transparent heuristic — average retrieval similarity scaled by how many
distinct source documents contributed evidence, capped at 0.99 — rather than an
LLM-self-reported number, since self-reported LLM confidence is not well calibrated
without a dedicated eval harness. `missing_evidence` flips true whenever fewer than 2
distinct documents were found, directly enforcing the brief's "flag missing evidence"
requirement rather than leaving it to the LLM's judgment. Documented as a heuristic to be
replaced with an eval-set-calibrated score in production (see Future Roadmap in PLAN.md).

## What I'd change for production

- Replace the character-window chunker with a structure-aware splitter per document type
  (e.g. row-aware for CSVs, paragraph-aware for emails/PDFs).
- Add hybrid search (BM25 + semantic) and a reranker, since pure dense retrieval degrades
  on exact-match queries (SKU numbers, ticket IDs).
- Move ingestion off FastAPI `BackgroundTasks` onto a real task queue (Celery/RQ) so large
  uploads don't compete with the request-handling event loop.
- Add an evaluation harness with a fixed set of question → expected-source pairs, run in
  CI, so retrieval/citation regressions are caught automatically rather than eyeballed.
- Add RBAC and real multi-tenant auth once beyond the single-seeded-user prototype stage.
