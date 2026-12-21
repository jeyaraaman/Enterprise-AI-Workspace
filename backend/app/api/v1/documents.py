
import os
import shutil
import uuid
from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.user import User
from app.schemas.document import (
    DocumentResponse,
    DocumentSearchRequest,
    DocumentSearchResponse,
)
from app.services.document_parser import extract_text
from app.services.embedding_service import generate_embeddings
from app.services.semantic_search import semantic_search
from app.services.text_chunker import chunk_text


router = APIRouter()

UPLOAD_DIR = "uploads"
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB

ALLOWED_FILE_TYPES = {
    "application/pdf": ".pdf",
    "text/plain": ".txt",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
}

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx"}


# --------------------------------------------------
# UPLOAD AND PROCESS DOCUMENT
# POST /api/v1/documents/upload
# --------------------------------------------------

@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    file_path = None

    try:
        original_filename = Path(
            file.filename or ""
        ).name

        extension = Path(original_filename).suffix.lower()

        if extension not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported file type. Upload a PDF, DOCX, or TXT file.",
            )

        expected_content_type = {
            ".pdf": "application/pdf",
            ".txt": "text/plain",
            ".docx": (
                "application/vnd.openxmlformats-officedocument."
                "wordprocessingml.document"
            ),
        }[extension]

        # Browsers sometimes send application/octet-stream.
        # The extension is also checked above.
        if file.content_type not in (
            expected_content_type,
            "application/octet-stream",
            None,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The file extension and content type do not match.",
            )

        os.makedirs(UPLOAD_DIR, exist_ok=True)

        unique_filename = f"{uuid.uuid4()}{extension}"
        file_path = os.path.join(
            UPLOAD_DIR,
            unique_filename,
        )

        # Save in chunks and enforce the size limit while
        # writing, rather than copying an unlimited file.
        file_size = 0

        with open(file_path, "wb") as buffer:
            while True:
                content = file.file.read(1024 * 1024)

                if not content:
                    break

                file_size += len(content)

                if file_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail="Maximum file size is 20 MB.",
                    )

                buffer.write(content)

        if file_size == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The uploaded file is empty.",
            )

        # 1. Extract document text.
        extracted_text = extract_text(file_path)

        if not extracted_text or not extracted_text.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "No readable text was found. "
                    "Scanned PDFs may require OCR."
                ),
            )

        # 2. Split text into chunks.
        chunks = chunk_text(extracted_text)

        if not chunks:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No usable text chunks were created.",
            )

        # 3. Generate vector embeddings.
        embeddings = generate_embeddings(chunks)

        if len(embeddings) != len(chunks):
            raise RuntimeError(
                "The number of embeddings does not match "
                "the number of text chunks."
            )

        # 4. Create the document record.
        document = Document(
            filename=unique_filename,
            original_filename=original_filename,
            file_type=expected_content_type,
            file_size=file_size,
            file_path=file_path,
            extracted_text=extracted_text,
            status="processed",
            owner_id=current_user.id,
        )

        db.add(document)
        db.flush()

        # 5. Save chunks and their embeddings.
        for index, (chunk, embedding) in enumerate(
            zip(chunks, embeddings)
        ):
            db.add(
                DocumentChunk(
                    document_id=document.id,
                    chunk_index=index,
                    content=chunk,
                    embedding=embedding,
                )
            )

        # Save document and chunks together.
        db.commit()
        db.refresh(document)

        return document

    except HTTPException:
        db.rollback()

        if file_path and os.path.exists(file_path):
            os.remove(file_path)

        raise

    except Exception as error:
        db.rollback()

        if file_path and os.path.exists(file_path):
            os.remove(file_path)

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Document processing failed: {str(error)}",
        ) from error

    finally:
        file.file.close()


# --------------------------------------------------
# SEMANTIC SEARCH
# POST /api/v1/documents/search
# --------------------------------------------------

@router.post(
    "/search",
    response_model=DocumentSearchResponse,
)
def search_documents(
    request: DocumentSearchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        results = semantic_search(
            db=db,
            user_id=current_user.id,
            query=request.query,
            top_k=request.top_k,
        )

        return {
            "query": request.query,
            "results": results,
        }

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error


# --------------------------------------------------
# LIST USER DOCUMENTS
# GET /api/v1/documents/
# --------------------------------------------------

@router.get(
    "/",
    response_model=list[DocumentResponse],
)
def get_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    documents = (
        db.query(Document)
        .filter(Document.owner_id == current_user.id)
        .order_by(Document.created_at.desc())
        .all()
    )

    return documents


# --------------------------------------------------
# GET ONE DOCUMENT
# GET /api/v1/documents/{document_id}
# --------------------------------------------------

@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
)
def get_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    document = (
        db.query(Document)
        .filter(
            Document.id == document_id,
            Document.owner_id == current_user.id,
        )
        .first()
    )

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    return document


# --------------------------------------------------
# DELETE DOCUMENT AND ITS CHUNKS
# DELETE /api/v1/documents/{document_id}
# --------------------------------------------------

@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    document = (
        db.query(Document)
        .filter(
            Document.id == document_id,
            Document.owner_id == current_user.id,
        )
        .first()
    )

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    file_path = document.file_path

    try:
        # The Document model's cascade relationship
        # should delete its associated document chunks.
        db.delete(document)
        db.commit()

    except Exception as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete document.",
        ) from error

    # Remove the physical file after the database deletion.
    if file_path and os.path.exists(file_path):
        try:
            os.remove(file_path)
        except OSError:
            # The database deletion has already succeeded.
            # A leftover file can be cleaned up separately.
            pass

    return None