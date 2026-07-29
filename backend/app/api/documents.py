from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_user_id
from app.database import qdrant_client
from app.database.db import get_db
from app.models.models import Document
from app.schemas.schemas import DocumentOut, UploadResponse
from app.services.document_service import process_document

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.post("/upload", response_model=UploadResponse, status_code=202)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile,
    department: str | None = None,
    warehouse: str | None = None,
    supplier: str | None = None,
    month: str | None = None,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    raw_bytes = await file.read()
    file_type = file.filename.rsplit(".", 1)[-1] if "." in file.filename else "unknown"

    document = Document(
        filename=file.filename,
        source="upload",
        department=department,
        file_type=file_type,
        uploaded_by=user_id,
        processing_status="processing",
    )
    db.add(document)
    await db.commit()
    await db.refresh(document)

    background_tasks.add_task(
        process_document, db, document, raw_bytes, department, warehouse, supplier, month
    )

    return UploadResponse(document_id=document.id, filename=document.filename, status="processing")


@router.get("", response_model=list[DocumentOut])
async def list_documents(db: AsyncSession = Depends(get_db), user_id: str = Depends(get_current_user_id)):
    result = await db.execute(select(Document))
    docs = result.scalars().all()
    return [
        DocumentOut(
            id=d.id,
            filename=d.filename,
            department=d.department,
            source=d.source,
            file_type=d.file_type,
            upload_date=d.upload_date.isoformat(),
            processing_status=d.processing_status,
        )
        for d in docs
    ]


@router.delete("/{document_id}", status_code=204)
async def delete_document(
    document_id: str, db: AsyncSession = Depends(get_db), user_id: str = Depends(get_current_user_id)
):
    result = await db.execute(select(Document).where(Document.id == document_id))
    document = result.scalar_one_or_none()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    qdrant_client.delete_by_document_id(document_id)
    await db.execute(delete(Document).where(Document.id == document_id))
    await db.commit()
