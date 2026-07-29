# NovaCart AI Enterprise Intelligence Platform — Project Plan

Prepared for the Horrazon AI Round II Engineering Assessment.
Stack: **React + FastAPI + PostgreSQL + Qdrant + Gemini**

---

## 1. Project Scope & Goals

**Purpose:** Prove out an evidence-backed RAG + reasoning system that answers multi-hop
business questions ("Why did refunds increase in March?") over a small synthetic
enterprise dataset, citing sources and flagging uncertainty — a scoped slice of the full
NovaCart vision, per Section 6 of the brief.

**Success criteria (for the 36h submission):**
- A user can log in, upload/seed documents, and ask a natural-language question.
- The answer chains evidence across **at least 2 document types** (e.g. refunds + warehouse logs).
- Every answer includes citations (doc + chunk id) and a confidence/uncertainty flag.
- The whole stack runs via `docker compose up`.
- README + design-decisions note + architecture diagram are complete and accurate.

**Success metrics (how we'll self-check before submitting):**
- Retrieval: top-k semantic search returns the "planted" relevant chunk for ≥8/10 seeded test questions.
- Groundedness: 0 answers that assert a fact with no supporting citation.
- Latency: chat query round-trip < 6s locally on the seeded dataset.
- At least 3 automated tests pass in CI/local run (chunking, retrieval, one API integration test).

**Non-goals (explicitly out of scope, per brief Section 6.3):**
- Fine-tuning, Kubernetes, enterprise SSO, billing, mobile/voice, OCR, multi-agent swarms.
- Reproducing NovaCart's full real dataset scale (1.2M customers etc.) — synthetic 10–30 docs only.

---

## 2. MVP Feature List

**Frontend (React)**
- Login screen (single seeded user, JWT)
- Dashboard: doc count, processed count, AI status, recent questions
- Documents screen: upload, list, status, delete
- Chat screen: ask question → answer + citations + confidence panel
- Settings: profile/logout (stub)

**Backend (FastAPI)**
- Auth: `POST /api/auth/login` (JWT)
- Documents: upload, list, delete, processing status
- Chat: `POST /api/chat/query` → multi-hop RAG answer
- Health: `GET /api/health`

**Data layer**
- PostgreSQL: users, documents, conversations, messages, processing_logs
- Qdrant: `novacart_documents` collection, payload-filtered by department/source/month/warehouse/supplier

**Core user flow**
1. Login → 2. Upload synthetic docs (or auto-seed on first boot) → 3. Pipeline chunks + embeds + indexes → 4. Ask a question → 5. Agent retrieves → filters → validates evidence → reasons → cites → 6. User reviews answer + evidence panel.

---

## 3. Data Model & API Design

### 3.1 Entities & relationships
```
users (1) ──< conversations (1) ──< messages
users (1) ──< documents (1) ──< processing_logs
documents (1) ──< chunks (stored in Qdrant, referenced by document_id)
```

**users**: id (UUID, PK), name, email (unique), password_hash, role, created_at
**documents**: id (UUID, PK), filename, source, department, file_type, uploaded_by (FK users), upload_date, processing_status
**conversations**: id (UUID, PK), user_id (FK), started_at
**messages**: id (UUID, PK), conversation_id (FK), role (user/assistant), message, timestamp
**processing_logs**: id (UUID, PK), document_id (FK), step, status, execution_time

### 3.2 Authentication strategy
- JWT bearer tokens, `python-jose` for signing, `passlib[bcrypt]` for password hashing.
- Single seeded demo user for the assessment (`demo@novacart.ai`); middleware validates `Authorization: Bearer <token>` on protected routes.
- Out of scope: RBAC, SSO, refresh-token rotation (documented as future work).

### 3.3 API contract (OpenAPI-style summary — see `docs/API.md` for full detail)

**POST /api/auth/login**
```json
// Request
{ "email": "demo@novacart.ai", "password": "password123" }
// 200 Response
{ "access_token": "jwt-token", "token_type": "bearer" }
// 401 Response
{ "detail": "Invalid credentials" }
```

**POST /api/documents/upload** (multipart/form-data, auth required)
```json
// 202 Response
{ "document_id": "uuid", "filename": "refund_report_march.csv", "status": "processing" }
```

**GET /api/documents** (auth required)
```json
[{ "id": "uuid", "filename": "...", "department": "...", "status": "completed", "upload_date": "..." }]
```

**DELETE /api/documents/{id}** (auth required) → `204 No Content`

**POST /api/chat/query** (auth required)
```json
// Request
{ "question": "Why did refunds increase in March?", "conversation_id": "uuid|null" }
// 200 Response
{
  "answer": "Refunds increased because Supplier Alpha shipped defective packaging...",
  "citations": [
    { "document": "Refund_Report_March.csv", "chunk_id": "chunk-12", "snippet": "..." },
    { "document": "Warehouse_Log.csv", "chunk_id": "chunk-08", "snippet": "..." }
  ],
  "confidence": 0.93,
  "missing_evidence": false,
  "conversation_id": "uuid"
}
```

**GET /api/health** → `{ "status": "healthy" }`

**Error handling convention:** all errors return `{ "detail": "<message>" }` with standard HTTP codes — 400 (bad input), 401 (auth), 404 (not found), 422 (validation, FastAPI default), 500 (server), 503 (LLM/embedding provider timeout).

---

## 4. System Architecture Overview

```
React (Vite) ──HTTPS/REST──▶ FastAPI
                                │
                 ┌──────────────┼───────────────┐
                 ▼                              ▼
           PostgreSQL                    Agentic RAG Engine
     (users, docs, chat, logs)                  │
                 ▲                 ┌─────────────┼─────────────┐
                 │                 ▼             ▼             ▼
          Repository Layer   Chunker/Loader  Gemini Embed   Gemini LLM
                 │                 │             │             │
                 └─────────────────┴──────▶  Qdrant Vector DB ◀┘
                                     (chunks + metadata payload)
```

**Auth flow:** Login → FastAPI verifies password hash → issues JWT → React stores token in memory/context → attaches `Authorization` header on every request → FastAPI dependency validates + injects `current_user`.

**Ingestion data flow:** Upload → save file → background task: load → chunk (size 1000/overlap 200) → embed via Gemini → upsert into Qdrant with metadata payload → update `processing_status` in Postgres.

**Query/reasoning flow:** Question → validate → embed question → Qdrant semantic search (top-k) → optional metadata filter → evidence validation/re-ranking → Gemini reasoning prompt (evidence-only, cite-everything) → attach citations + confidence → persist message → return JSON.

**Deployment topology:** Docker Compose with 4 services — `frontend`, `backend`, `postgres`, `qdrant` — on a shared bridge network; `backend` is the only service with a public LLM API dependency (Gemini, outbound HTTPS only).

---

## 5. Tech Choices & Rationale

| Layer | Choice | Why | Trade-off |
|---|---|---|---|
| Frontend | React 18 + Vite | Fast dev loop, component reuse, no CRA overhead | SPA-only, no SSR |
| Backend | FastAPI + Pydantic v2 | Async I/O for LLM/embedding calls, auto OpenAPI docs, strong validation | Python GIL for CPU-bound chunking (fine at this scale) |
| ORM | SQLAlchemy 2.0 (async) + Alembic | Explicit schema control, migration history | More boilerplate than an ODM |
| DB | PostgreSQL 16 | ACID, relational integrity for users/docs/chat | Overkill at MVP scale, but matches production intent |
| Vector store | Qdrant | Native payload filtering (department/warehouse/month/supplier), simple REST/gRPC client, easy local Docker | Extra container vs. pgvector-in-Postgres |
| Embeddings | Gemini `text-embedding-004` (or current embedding model) | Free/cheap tier, good semantic quality, avoids a second provider key | Dimension/model choice must stay fixed for a given Qdrant collection |
| LLM | Gemini `gemini-2.5-flash` (or current flash-tier model) | Strong reasoning/latency/cost balance | Slightly less mature tool-calling ecosystem than OpenAI at time of writing — mitigated by keeping the agent logic explicit rather than tool-call-heavy |
| Orchestration | Lightweight custom state-graph (LangGraph-style nodes) | Explicit, debuggable multi-step flow; avoids pulling in the full LangChain dependency tree for a scoped MVP | If you want literal LangGraph/LangChain, swap `ai/graph/graph.py` — the node contracts are designed to map 1:1 |
| Auth | JWT (python-jose + passlib) | Lightweight, appropriate for prototype | No refresh tokens / RBAC yet |
| Containerization | Docker Compose | One-command reviewer setup | Not horizontally scalable (documented as future work) |

**Note on LangGraph/LangChain:** the brief's HLD/LLD reference LangGraph + LangChain + OpenAI. Given your stated preference for Gemini, the scaffold implements the *same node contract* (`AgentState`, sequential nodes) as a small dependency-free state machine, so you can defend it as "LangGraph-equivalent orchestration" in the interview, or swap in real `langgraph`/`langchain-google-genai` packages later with minimal refactor (see `docs/Design-Decisions.md`).

---

## 6. Deployment & Environment Setup

- **Local dev:** `docker compose up --build` brings up Postgres, Qdrant, backend (port 8000), frontend (port 5173).
- **Env vars** (see `.env.example`): `DATABASE_URL`, `QDRANT_URL`, `GEMINI_API_KEY`, `JWT_SECRET`, `JWT_EXPIRE_MINUTES`, `CHUNK_SIZE`, `CHUNK_OVERLAP`, `EMBEDDING_MODEL`, `LLM_MODEL`.
- **Secrets:** never commit `.env`; only `.env.example` with placeholders is committed. Rotate any key that has ever been pasted into a chat, ticket, or doc.
- **CI/CD (documented, not required to implement):** GitHub Actions running `pytest` + `docker build` on PR; a `main`-branch deploy stage is out of scope for this assessment.
- **Kubernetes:** explicitly out of scope per Section 6.3 — noted in Future Roadmap only.

---

## 7. Deliverables & Milestones (mapped to the 36h suggested pacing)

| Phase | Hours | Deliverable | Acceptance criteria |
|---|---|---|---|
| 0. Setup | 0–4 | Repo skeleton, Docker Compose skeleton, this plan | `docker compose config` validates; empty health endpoint returns 200 |
| 1. Data + ingestion | 4–10 | Synthetic dataset (3+ types, seeded inconsistencies), loader + chunker + Gemini embeddings + Qdrant upsert | Re-running ingestion is idempotent; chunk count matches expectation for seed docs |
| 2. Retrieval + agent | 10–20 | Semantic search + metadata filter; state-machine agent (retrieve → filter → validate → reason → cite) | A seeded multi-hop question returns correct citations from ≥2 doc types |
| 3. API + auth | 20–26 | All REST endpoints, JWT auth, error handling | Postman/pytest hits all endpoints with expected status codes |
| 4. Frontend | 26–30 | Login, Dashboard, Documents, Chat screens wired to API | Manual E2E: login → upload → ask → see cited answer |
| 5. Tests + hygiene | 30–33 | Unit + integration tests, structured logging | `pytest` passes; logs show structured JSON for each pipeline step |
| 6. Docs + demo | 33–36 | README, Design-Decisions.md, architecture diagram, demo video | A reviewer can clone, set `.env`, `docker compose up`, and reproduce the demo scenario |

---

## 8. Testing Plan

- **Unit tests:** chunker (size/overlap correctness), metadata filter logic, JWT encode/decode, citation formatter.
- **Integration tests:** upload → processing_status transitions to `completed`; login → protected route with/without token.
- **API tests:** `httpx.AsyncClient` against the FastAPI app for all 5 endpoints, including error paths (bad file, wrong password, missing question).
- **Manual E2E scenarios (from the brief):** (1) upload + multi-hop question, (2) delete doc → verify it drops from retrieval, (3) ask an out-of-evidence question → verify `missing_evidence: true`.
- **Target coverage:** not a hard %, but every module in `backend/app/ai/` and `backend/app/api/` should have ≥1 test.

---

## 9. Non-Functional Requirements

- **Security:** hashed passwords, JWT expiry, input validation via Pydantic, CORS restricted to the frontend origin, no secrets in source control.
- **Performance:** async endpoints for I/O-bound embedding/LLM calls; background task for ingestion so upload doesn't block.
- **Observability:** structured JSON logs per pipeline step (upload, chunk, embed, retrieve, LLM call, error) — file or stdout, reviewer-visible via `docker compose logs backend`.
- **Accessibility:** semantic HTML, labeled form inputs, keyboard-navigable chat form (basic pass, not a full audit).
- **Reliability targets (assessment scale, not production):** health check always green when dependencies are up; graceful 503 if Gemini is unreachable rather than a stack trace.

---

## 10. Confirmed Constraints (per your message)

- Frontend: React.js — confirmed.
- Backend: FastAPI — confirmed.
- Database: PostgreSQL — confirmed.
- Vector DB: Qdrant — confirmed.
- LLM/embeddings provider: Gemini — confirmed (replacing the PRD's OpenAI references).
- Auth: JWT, single seeded user — assumed default, matches brief's "basic auth is acceptable."
- Testing tool: `pytest` + `httpx` — assumed default; say the word if you'd rather use something else.

If any of these should change, the scaffold below is structured so swapping (e.g. adding a second LLM provider, or moving to real LangGraph) touches only the `ai/` package.

---

## 11. What's in the starter scaffold vs. what you still build

**Included (working skeleton):**
- Full folder structure matching the PRD's LLD
- FastAPI app with routers, JWT auth, Pydantic schemas, SQLAlchemy models
- Qdrant client wrapper + Gemini embeddings/LLM wrapper
- Chunker, loader, citation formatter, and a sequential agent state-machine
- Docker Compose (backend, frontend, postgres, qdrant), Dockerfiles, `.env.example`
- Sample synthetic dataset (orders, refunds, warehouse logs, supplier reports, support tickets) with the multi-hop "March refunds" scenario pre-planted
- Sample pytest tests

**You still need to:**
- Wire the frontend chat/document UI to real API calls (a functional but minimal version is included)
- Run ingestion against the sample dataset and validate retrieval quality
- Fill in `.env` with your rotated Gemini key
- Write the demo video and finalize `docs/Design-Decisions.md` with your own reasoning/trade-offs
- Add more seeded test questions if you want stronger eval coverage
