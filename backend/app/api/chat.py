from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_user_id
from app.database.db import get_db
from app.schemas.schemas import ChatRequest, ChatResponse
from app.services.chat_service import answer_question

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("/query", response_model=ChatResponse)
async def query(
    payload: ChatRequest,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    metadata_filter = {
        "department": payload.department,
        "warehouse": payload.warehouse,
        "supplier": payload.supplier,
        "month": payload.month,
    }
    metadata_filter = {k: v for k, v in metadata_filter.items() if v}

    try:
        return await answer_question(
            db, user_id, payload.question, payload.conversation_id, metadata_filter or None
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
