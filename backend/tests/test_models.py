
import pytest

from datetime import datetime, timedelta

from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.compiler import compiles
from pgvector.sqlalchemy import Vector

from app.db.base import Base

from app.models.user import User
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.conversation import Conversation
from app.models.chat_message import ChatMessage


# SQLite compatibility for PostgreSQL pgvector columns.
@compiles(Vector, "sqlite")
def compile_vector_sqlite(type_, compiler, **kwargs):
    return "TEXT"


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)

    TestingSession = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    session = TestingSession()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def create_user(db, email="test@example.com"):
    user = User(
        email=email,
        full_name="Test User",
        hashed_password="hashed_password_value",
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def create_document(db, user, filename="guide.pdf"):
    document = Document(
        filename=filename,
        original_filename=filename,
        file_type="application/pdf",
        file_size=1024,
        file_path=f"uploads/{filename}",
        owner_id=user.id,
    )

    db.add(document)
    db.commit()
    db.refresh(document)

    return document


# User model tests

def test_user_creation(db_session):
    user = create_user(db_session)

    assert user.id is not None
    assert user.email == "test@example.com"
    assert user.full_name == "Test User"
    assert user.hashed_password == "hashed_password_value"


def test_user_default_values(db_session):
    user = create_user(db_session)

    assert user.is_active is True
    assert isinstance(user.created_at, datetime)
    assert isinstance(user.updated_at, datetime)


def test_user_email_must_be_unique(db_session):
    create_user(db_session)

    duplicate = User(
        email="test@example.com",
        full_name="Another User",
        hashed_password="another_hash",
    )

    db_session.add(duplicate)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()


def test_user_email_cannot_be_null(db_session):
    user = User(
        email=None,
        full_name="Test User",
        hashed_password="password_hash",
    )

    db_session.add(user)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()


# Document model tests

def test_document_creation(db_session):
    user = create_user(db_session)
    document = create_document(db_session, user)

    assert document.id is not None
    assert document.filename == "guide.pdf"
    assert document.original_filename == "guide.pdf"
    assert document.owner_id == user.id


def test_document_default_status(db_session):
    user = create_user(db_session)
    document = create_document(db_session, user)

    assert document.status == "uploaded"


def test_document_owner_relationship(db_session):
    user = create_user(db_session)
    document = create_document(db_session, user)

    assert document.owner.id == user.id
    assert document in user.documents


def test_document_requires_valid_owner(db_session):
    document = Document(
        filename="guide.pdf",
        original_filename="guide.pdf",
        file_type="application/pdf",
        file_size=1024,
        file_path="uploads/guide.pdf",
        owner_id=9999,
    )

    db_session.add(document)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()


# DocumentChunk model tests

def test_document_chunk_creation(db_session):
    user = create_user(db_session)
    document = create_document(db_session, user)

    chunk = DocumentChunk(
        document_id=document.id,
        chunk_index=0,
        content="Machine learning fundamentals.",
    )

    db_session.add(chunk)
    db_session.commit()
    db_session.refresh(chunk)

    assert chunk.id is not None
    assert chunk.document_id == document.id
    assert chunk.chunk_index == 0
    assert chunk.content == "Machine learning fundamentals."


def test_document_chunk_allows_null_embedding(db_session):
    user = create_user(db_session)
    document = create_document(db_session, user)

    chunk = DocumentChunk(
        document_id=document.id,
        chunk_index=0,
        content="Document content.",
        embedding=None,
    )

    db_session.add(chunk)
    db_session.commit()

    assert chunk.embedding is None


def test_document_chunk_relationship(db_session):
    user = create_user(db_session)
    document = create_document(db_session, user)

    chunk = DocumentChunk(
        document_id=document.id,
        chunk_index=0,
        content="Document content.",
    )

    db_session.add(chunk)
    db_session.commit()

    assert chunk.document.id == document.id
    assert chunk in document.chunks


# Conversation model tests

def test_conversation_creation(db_session):
    user = create_user(db_session)

    conversation = Conversation(user_id=user.id)

    db_session.add(conversation)
    db_session.commit()
    db_session.refresh(conversation)

    assert conversation.id is not None
    assert conversation.user_id == user.id
    assert conversation.title == "New Chat"


def test_conversation_owner_relationship(db_session):
    user = create_user(db_session)

    conversation = Conversation(user_id=user.id)

    db_session.add(conversation)
    db_session.commit()

    assert conversation.owner.id == user.id
    assert conversation in user.conversations


# ChatMessage model tests

def test_chat_message_creation(db_session):
    user = create_user(db_session)

    conversation = Conversation(user_id=user.id)
    db_session.add(conversation)
    db_session.commit()

    message = ChatMessage(
        conversation_id=conversation.id,
        role="user",
        content="Explain machine learning.",
    )

    db_session.add(message)
    db_session.commit()
    db_session.refresh(message)

    assert message.id is not None
    assert message.role == "user"
    assert message.content == "Explain machine learning."
    assert message.source_metadata is None


def test_chat_message_stores_source_metadata(db_session):
    user = create_user(db_session)

    conversation = Conversation(user_id=user.id)
    db_session.add(conversation)
    db_session.commit()

    metadata = {
        "company_sources": [
            {
                "document_id": 1,
                "document_name": "guide.pdf",
            }
        ],
        "web_sources": [],
    }

    message = ChatMessage(
        conversation_id=conversation.id,
        role="assistant",
        content="The document explains machine learning.",
        source_metadata=metadata,
    )

    db_session.add(message)
    db_session.commit()
    db_session.refresh(message)

    assert message.source_metadata == metadata


def test_conversation_messages_are_ordered(db_session):
    user = create_user(db_session)

    conversation = Conversation(user_id=user.id)
    db_session.add(conversation)
    db_session.commit()

    first_time = datetime(2026, 12, 20, 10, 0, 0)

    first_message = ChatMessage(
        conversation_id=conversation.id,
        role="user",
        content="First message",
        created_at=first_time,
    )

    second_message = ChatMessage(
        conversation_id=conversation.id,
        role="assistant",
        content="Second message",
        created_at=first_time + timedelta(seconds=10),
    )

    db_session.add_all([second_message, first_message])
    db_session.commit()
    db_session.expire(conversation, ["messages"])

    assert conversation.messages[0].content == "First message"
    assert conversation.messages[1].content == "Second message"


# ORM cascade tests

def test_deleting_document_deletes_its_chunks(db_session):
    user = create_user(db_session)
    document = create_document(db_session, user)

    chunk = DocumentChunk(
        document_id=document.id,
        chunk_index=0,
        content="Document content.",
    )

    db_session.add(chunk)
    db_session.commit()

    document_id = document.id
    chunk_id = chunk.id

    db_session.delete(document)
    db_session.commit()

    assert db_session.get(Document, document_id) is None
    assert db_session.get(DocumentChunk, chunk_id) is None


def test_deleting_conversation_deletes_its_messages(db_session):
    user = create_user(db_session)

    conversation = Conversation(user_id=user.id)
    db_session.add(conversation)
    db_session.commit()

    message = ChatMessage(
        conversation_id=conversation.id,
        role="user",
        content="Test message",
    )

    db_session.add(message)
    db_session.commit()

    conversation_id = conversation.id
    message_id = message.id

    db_session.delete(conversation)
    db_session.commit()

    assert db_session.get(Conversation, conversation_id) is None
    assert db_session.get(ChatMessage, message_id) is None
