# Create the first model
# 1. knowledge_documents
# Stores information about uploaded runbooks, PDFs and incident documents.
# knowledge_documents
# id (Primary Key)
# title, file_name, checksum, status


from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from sqlalchemy import (
    DateTime,
    Enum as SQLAlchemyEnum,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

# Represents the processing lifecycle of an uploaded document.
class DocumentStatus(str, Enum):
    UPLOADED = "UPLOADED"
    PROCESSING = "PROCESSING"
    PROCESSED = "PROCESSED"
    FAILED = "FAILED"


# Stores metadata about each uploaded knowledge-base document.
class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    # Unique identifier for each document.
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    # Check the file_size field placement
    file_size: Mapped[int] = mapped_column(
    Integer,
    nullable=False,
    )

    # Human-readable document title.
    title: Mapped[str] = mapped_column(String(255), nullable=False)

    # Original uploaded filename.
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)

    # File extension/type, such as PDF or TXT.
    file_type: Mapped[str] = mapped_column(String(20), nullable=False)

    # Path where the original document is stored locally.
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)


# Why are we using checksum?
# Suppose an operations engineer uploads the same database troubleshooting PDF twice. 
# The SHA-256 checksum helps identify duplicate content and avoid unnecessary reprocessing.

    checksum: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        nullable=False,
        index=True,
    )

    # Allows multiple versions of a document.
    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
    )

    # Tracks document ingestion and processing.
    status: Mapped[DocumentStatus] = mapped_column(
        SQLAlchemyEnum(DocumentStatus, name="document_status"),
        nullable=False,
        default=DocumentStatus.UPLOADED,
    )

    # References the user who uploaded this document.
    uploaded_by: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )

    # Records when the document was uploaded.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    # One document can contain multiple chunks.
    # Deleting a document also removes its associated chunks.
    chunks = relationship(
        "DocumentChunk",
        back_populates="document",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
