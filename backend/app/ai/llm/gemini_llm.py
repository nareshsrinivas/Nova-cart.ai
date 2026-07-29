import google.generativeai as genai

from app.core.config import settings

genai.configure(api_key=settings.gemini_api_key)

_model = genai.GenerativeModel(settings.llm_model)

SYSTEM_PROMPT = """You are an enterprise AI analyst for NovaCart Global.
Rules:
- Never invent facts. Answer only from the evidence provided below.
- Every claim must be traceable to one of the evidence snippets.
- If the evidence is insufficient to answer confidently, say so explicitly
  and set your confidence low rather than guessing.
- Be concise: 2-4 sentences for the answer.
"""


def generate_answer(question: str, evidence: list[dict]) -> str:
    evidence_block = "\n\n".join(
        f"[{item['document']} | {item['chunk_id']}]: {item['snippet']}" for item in evidence
    )
    prompt = (
        f"{SYSTEM_PROMPT}\n\n"
        f"Question: {question}\n\n"
        f"Evidence:\n{evidence_block if evidence_block else '(no evidence retrieved)'}\n\n"
        f"Answer:"
    )
    try:
        response = _model.generate_content(prompt)
        return response.text.strip()
    except Exception as exc:  # noqa: BLE001 - surface as a 503 upstream
        raise RuntimeError(f"Gemini generation call failed: {exc}") from exc
