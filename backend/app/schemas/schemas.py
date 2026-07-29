from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class DocumentOut(BaseModel):
    id: str
    filename: str
    department: str | None = None
    source: str
    file_type: str | None = None
    upload_date: str
    processing_status: str


class UploadResponse(BaseModel):
    document_id: str
    filename: str
    status: str


class ChatRequest(BaseModel):
    question: str = Field(min_length=3)
    conversation_id: str | None = None
    department: str | None = None
    warehouse: str | None = None
    supplier: str | None = None
    month: str | None = None


class Citation(BaseModel):
    document: str
    chunk_id: str
    snippet: str


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation]
    confidence: float
    missing_evidence: bool
    conversation_id: str


class HealthResponse(BaseModel):
    status: str
