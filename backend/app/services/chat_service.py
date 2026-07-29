import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.graph.graph import run_agent
from app.models.models import Conversation, Message
from app.schemas.schemas import ChatResponse, Citation


async def answer_question(
    db: AsyncSession,
    user_id: str,
    question: str,
    conversation_id: str | None,
    metadata_filter: dict | None,
) -> ChatResponse:
    if not conversation_id:
        conversation = Conversation(id=str(uuid.uuid4()), user_id=user_id)
        db.add(conversation)
        await db.flush()
        conversation_id = conversation.id

    db.add(Message(conversation_id=conversation_id, role="user", message=question))

    state = run_agent(question, metadata_filter=metadata_filter)

    db.add(Message(conversation_id=conversation_id, role="assistant", message=state.answer))
    await db.commit()

    return ChatResponse(
        answer=state.answer,
        citations=[Citation(**c) for c in state.citations],
        confidence=state.confidence,
        missing_evidence=state.missing_evidence,
        conversation_id=conversation_id,
    )
