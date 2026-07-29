import logging
import time

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.chunking.chunker import chunk_text
from app.ai.embeddings.gemini_embeddings import embed_text
from app.ai.loaders.loader import load_text
from app.database import qdrant_client
from app.models.models import Document, ProcessingLog

logger = logging.getLogger("novacart")


async def process_document(
    db: AsyncSession,
    document: Document,
    raw_bytes: bytes,
    department: str | None = None,
    warehouse: str | None = None,
    supplier: str | None = None,
    month: str | None = None,
) -> None:
    """
    Full ingestion pipeline for one document: extract text, chunk, embed each
    chunk, upsert into Qdrant with metadata, and update processing_status.
    Designed to be called from a FastAPI BackgroundTask so upload responds fast.
    """
    steps = ["load", "chunk", "embed", "index"]
    try:
        start = time.perf_counter()
        text = load_text(document.filename, raw_bytes)
        _log_step(db, document.id, "load", "success", time.perf_counter() - start)

        start = time.perf_counter()
        chunks = chunk_text(text)
        _log_step(db, document.id, "chunk", "success", time.perf_counter() - start)

        start = time.perf_counter()
        points = []
        for i, chunk in enumerate(chunks):
            vector = embed_text(chunk)
            points.append(
                {
                    "vector": vector,
                    "text": chunk,
                    "document_id": document.id,
                    "chunk_id": f"chunk-{i:02d}",
                    "department": department,
                    "warehouse": warehouse,
                    "supplier": supplier,
                    "month": month,
                    "source": document.source,
                    "filename": document.filename,
                }
            )
        _log_step(db, document.id, "embed", "success", time.perf_counter() - start)

        start = time.perf_counter()
        if points:
            qdrant_client.upsert_chunks(points)
        _log_step(db, document.id, "index", "success", time.perf_counter() - start)

        document.processing_status = "completed"
    except Exception as exc:  # noqa: BLE001
        logger.error(f"document processing failed: {exc}", extra={"step": "process_document"})
        document.processing_status = "failed"
    finally:
        db.add(document)
        await db.commit()


def _log_step(db: AsyncSession, document_id: str, step: str, status: str, execution_time: float) -> None:
    db.add(ProcessingLog(document_id=document_id, step=step, status=status, execution_time=execution_time))
