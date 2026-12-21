
from datetime import datetime

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    conversation_id: int | None = None
    top_k: int = Field(default=5, ge=1, le=20)
    similarity_threshold: float = Field(
        default=0.50,
        ge=0.0,
        le=1.0,
    )


class ConversationCreate(BaseModel):
    title: str = "New Chat"


class ConversationResponse(BaseModel):
    id: int
    title: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


from typing import Any

class ConversationDetailResponse(ConversationResponse):
    messages: list[ConversationMessageResponse]


class ChatSource(BaseModel):
    document_id: int
    document_name: str
    chunk_id: int
    chunk_index: int
    similarity: float
    content: str = ""


class WebSource(BaseModel):
    title: str
    url: str
    snippet: str


class CompanyAnswer(BaseModel):
    answer: str
    sources: list[ChatSource]


class CombinedAnswer(BaseModel):
    answer: str
    source_type: str
    company_sources: list[ChatSource]
    web_sources: list[WebSource]


class ChatResponse(BaseModel):
    question: str
    conversation_id: int | None = None
    company_answer: CompanyAnswer
    combined_answer: CombinedAnswer

class ConversationMessageResponse(BaseModel):
    id: int
    role: str
    content: str
    source_metadata: dict[str, Any] | None = None
    created_at: datetime

    class Config:
        from_attributes = True