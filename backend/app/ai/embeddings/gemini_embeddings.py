import google.generativeai as genai

from app.core.config import settings

genai.configure(api_key=settings.gemini_api_key)


def embed_text(text: str, task_type: str = "retrieval_document") -> list[float]:
    """
    Wraps Gemini's embedding endpoint. task_type differs for indexing
    ("retrieval_document") vs. querying ("retrieval_query") to get the best
    quality from the model.
    """
    try:
        result = genai.embed_content(
            model=settings.embedding_model,
            content=text,
            task_type=task_type,
        )
        return result["embedding"]
    except Exception as exc:  # noqa: BLE001 - surface as a 503 upstream
        raise RuntimeError(f"Gemini embedding call failed: {exc}") from exc


def embed_query(text: str) -> list[float]:
    return embed_text(text, task_type="retrieval_query")
