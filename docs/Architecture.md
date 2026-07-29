# Architecture

## Component diagram (mermaid)

```mermaid
flowchart TD
    U[User] --> FE[React Frontend]
    FE -->|HTTPS/REST + JWT| BE[FastAPI Backend]

    subgraph Backend
        BE --> AUTH[Auth Router]
        BE --> DOCS[Documents Router]
        BE --> CHAT[Chat Router]
        BE --> HEALTH[Health Router]
    end

    DOCS --> SVC1[Document Service]
    SVC1 --> LOADER[Loader]
    SVC1 --> CHUNKER[Chunker]
    SVC1 --> EMBED[Gemini Embeddings]
    SVC1 --> QDRANT[(Qdrant)]
    SVC1 --> PG[(PostgreSQL)]

    CHAT --> AGENT[Agent Pipeline]
    AGENT --> RETRIEVE[Retrieve Node]
    RETRIEVE --> QDRANT
    AGENT --> FILTER[Metadata Filter Node]
    AGENT --> VALIDATE[Evidence Validation Node]
    AGENT --> LLM[Gemini LLM - Reasoning]
    AGENT --> CITE[Citation Node]
    CHAT --> PG

    AUTH --> PG
```

## Data flow: document ingestion

```
Upload (multipart) -> FastAPI -> save Document row (status=processing)
   -> BackgroundTask: load text -> chunk (1000/200) -> embed each chunk (Gemini)
   -> upsert vectors + metadata payload into Qdrant
   -> update Document.processing_status = completed|failed
   -> ProcessingLog row written per step (load/chunk/embed/index)
```

## Data flow: chat query (multi-hop reasoning)

```
Question -> FastAPI /api/chat/query -> validate
   -> embed question (Gemini, retrieval_query mode)
   -> Qdrant semantic search (top-k, optional metadata filter)
   -> evidence validation (dedupe + rank)
   -> Gemini reasoning prompt (evidence-only, cite-everything system prompt)
   -> attach citations + heuristic confidence score
   -> persist Message rows (user + assistant) -> return JSON to frontend
```

## Deployment topology

```
docker-compose.yml
├── frontend   (Vite dev server, port 5173)
├── backend    (FastAPI/uvicorn, port 8000) ──▶ outbound HTTPS to Gemini API
├── postgres   (port 5432, named volume pg_data)
└── qdrant     (port 6333, named volume qdrant_data)

All four containers share a Compose-managed bridge network;
only frontend + backend ports are exposed to the host.
```
