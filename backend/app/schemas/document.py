from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentResponse(BaseModel):
    id: int
    filename: str
    original_filename: str
    file_type: str
    file_size: int
    file_path: str
    extracted_text: str | None = None
    status: str
    owner_id: int
    created_at: datetime
    updated_at: datetime | None = None

    model_config = ConfigDict(
        from_attributes=True
    )


class DocumentSearchRequest(BaseModel):
    query: str
    top_k: int = 5


class DocumentSearchResult(BaseModel):
    document_id: int
    document_name: str
    chunk_id: int
    chunk_index: int
    content: str
    similarity: float


class DocumentSearchResponse(BaseModel):
    query: str
    results: list[DocumentSearchResult]
