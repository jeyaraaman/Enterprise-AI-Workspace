from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.document_parser import extract_text
from app.services.embedding_service import generate_embeddings
from app.services.text_chunker import chunk_text


def process_document(
    db: Session,
    document: Document,
) -> int:
    """
    Re-process a document using the current parser,
    chunker, and embedding model.

    Existing chunks are deleted and regenerated.
    """

    # --------------------------------------------------
    # 1. Extract text from the original file
    # --------------------------------------------------

    extracted_text = extract_text(
        document.file_path
    )

    if not extracted_text.strip():
        raise ValueError(
            "No text could be extracted from the document."
        )

    # --------------------------------------------------
    # 2. Create new chunks
    # --------------------------------------------------

    chunks = chunk_text(
        extracted_text
    )

    if not chunks:
        raise ValueError(
            "No chunks were created from the document."
        )

    # --------------------------------------------------
    # 3. Generate embeddings in batch
    # --------------------------------------------------

    embeddings = generate_embeddings(
        chunks
    )

    if len(chunks) != len(embeddings):
        raise RuntimeError(
            "Number of embeddings does not match "
            "number of chunks."
        )

    # --------------------------------------------------
    # 4. Delete old chunks
    # --------------------------------------------------

    db.query(DocumentChunk).filter(
        DocumentChunk.document_id == document.id
    ).delete(
        synchronize_session=False
    )

    # --------------------------------------------------
    # 5. Create new chunks
    # --------------------------------------------------

    for index, (content, embedding) in enumerate(
        zip(chunks, embeddings)
    ):
        document_chunk = DocumentChunk(
            document_id=document.id,
            chunk_index=index,
            content=content,
            embedding=embedding,
        )

        db.add(document_chunk)

    # --------------------------------------------------
    # 6. Update document
    # --------------------------------------------------

    document.extracted_text = extracted_text
    document.status = "processed"

    db.commit()

    return len(chunks)