import uuid
from typing import Any

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels

from app.core.config import settings

_client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)

VECTOR_SIZE = 3072  # matches Gemini text-embedding-004 output dimension


def ensure_collection() -> None:
    collections = [c.name for c in _client.get_collections().collections]
    if settings.qdrant_collection not in collections:
        _client.create_collection(
            collection_name=settings.qdrant_collection,
            vectors_config=qmodels.VectorParams(size=VECTOR_SIZE, distance=qmodels.Distance.COSINE),
        )


def upsert_chunks(chunks: list[dict[str, Any]]) -> None:
    """
    Each chunk dict must contain: vector, text, document_id, chunk_id, department,
    warehouse, supplier, month, source, filename.
    """
    points = [
        qmodels.PointStruct(
            id=str(uuid.uuid4()),
            vector=chunk["vector"],
            payload={k: v for k, v in chunk.items() if k != "vector"},
        )
        for chunk in chunks
    ]
    _client.upsert(collection_name=settings.qdrant_collection, points=points)


def search(query_vector: list[float], top_k: int, metadata_filter: dict[str, Any] | None = None):
    qfilter = None
    if metadata_filter:
        qfilter = qmodels.Filter(
            must=[
                qmodels.FieldCondition(key=key, match=qmodels.MatchValue(value=value))
                for key, value in metadata_filter.items()
                if value is not None
            ]
        )
    return _client.search(
        collection_name=settings.qdrant_collection,
        query_vector=query_vector,
        query_filter=qfilter,
        limit=top_k,
    )


def delete_by_document_id(document_id: str) -> None:
    _client.delete(
        collection_name=settings.qdrant_collection,
        points_selector=qmodels.FilterSelector(
            filter=qmodels.Filter(
                must=[qmodels.FieldCondition(key="document_id", match=qmodels.MatchValue(value=document_id))]
            )
        ),
    )
