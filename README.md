# NovaCart AI Enterprise Intelligence Platform

Evidence-backed RAG + reasoning prototype built for the Horrazon AI Round II
Engineering Assessment. Given a synthetic multi-department dataset (orders,
refunds, warehouse logs, supplier quality reports, support tickets, internal
emails), the system answers natural-language business questions by chaining
evidence across document types and citing every claim.

See `PLAN.md` for the full project plan, `docs/Design-Decisions.md` for the
1-2 page rationale write-up, and `docs/Architecture.md` for the diagram.

## Tech stack

- Frontend: React 18 + Vite
- Backend: FastAPI (async), SQLAlchemy 2.0, python-jose, passlib
- Database: PostgreSQL 16
- Vector DB: Qdrant
- LLM + embeddings: Google Gemini (`gemini-2.5-flash`, `text-embedding-004`)
- Orchestration: a small sequential agent state-machine (LangGraph-equivalent
  node contract — see `backend/app/ai/graph/`)

## Prerequisites

- Docker + Docker Compose
- A Gemini API key from https://aistudio.google.com/apikey

## Setup

```bash
cp .env.example .env
# edit .env and paste in your GEMINI_API_KEY + a random JWT_SECRET
docker compose up --build
```

- Frontend: http://localhost:5173
- Backend docs (Swagger): http://localhost:8000/docs
- Qdrant dashboard: http://localhost:6333/dashboard

Demo login (seeded automatically on first boot):
- email: `demo@novacart.ai`
- password: `password123`

## Seeding the sample dataset

The `datasets/` folder contains a small synthetic dataset with a planted
multi-hop scenario ("why did refunds increase in March?") spanning refunds,
warehouse logs, supplier reports, and support tickets, plus three deliberate
inconsistencies (a duplicate refund record, a missing `delivery_date` field,
and a superseded policy email).

Upload the CSVs/txt files in `datasets/` through the Documents screen (or via
`POST /api/documents/upload`) before asking questions in the Chat screen.
`.pdf`/`.docx` loaders are stubbed — see `backend/app/ai/loaders/loader.py`.

## Running tests

```bash
docker compose exec backend pytest
```

(Some tests spin up the FastAPI app, which needs Postgres/Qdrant reachable —
run them inside the compose network as above rather than bare-metal.)

## Project structure

```
novacart-ai-platform/
├── backend/        # FastAPI app, AI pipeline, tests
├── frontend/        # React app
├── datasets/         # synthetic seed data
├── docs/             # architecture diagram + design decisions
├── PLAN.md           # full project plan (scope, API contract, milestones)
├── docker-compose.yml
└── .env.example
```

## Known limitations (see PLAN.md §11 and Future Roadmap for detail)

- No RBAC/refresh tokens — single seeded demo user, per brief's "basic auth is acceptable."
- `.pdf`/`.docx` ingestion not wired (stub raises a clear error) — CSV/TXT only in this scaffold.
- Confidence score is a simple heuristic (distinct-source-count × avg retrieval score), not an LLM-graded or eval-calibrated score.
- No conversational memory beyond storing messages (each query re-retrieves from scratch).
- Not horizontally scalable — single-instance Docker Compose only, by design for this assessment.

## Future work

Hybrid (semantic + BM25) search, multi-turn memory that actually conditions
retrieval on prior turns, structured report generation, real `langgraph`/
`langchain-google-genai` swap-in, RBAC, and Kubernetes deployment — all
explicitly out of scope for the 36-hour assessment per the brief.
