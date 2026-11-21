# Understand three important concepts
# A. self.db.add(document)
# Adds a SQLAlchemy object to the current transaction. It does not immediately guarantee that the record is committed.

# B. self.db.commit()
# Commits the transaction so the record is saved in PostgreSQL.

# C. self.db.refresh(document)
# Refreshes the object with values from the database, including generated values.

# Architect interview example: If an employee uploads the same incident runbook twice, 
# the service can calculate its SHA-256 checksum and ask the repository whether that checksum already exists. 
# This helps prevent duplicate documents.
# 

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.knowledge_document import KnowledgeDocument


class KnowledgeDocumentRepository:
    """
    Handles database operations for knowledge document metadata.
    """

    def __init__(self, db: Session):
        self.db = db

    def create(self, document: KnowledgeDocument) -> KnowledgeDocument:
        # Add the object to the session.
        self.db.add(document)

        # Commit upload metadata.
        self.db.commit()

        # Reload generated database values.
        self.db.refresh(document)

        return document

    def get_by_id(self, document_id: UUID) -> KnowledgeDocument | None:
        # Retrieve document using its primary key.
        return self.db.get(KnowledgeDocument, document_id)

    def get_by_checksum(self, checksum: str) -> KnowledgeDocument | None:
        # Query documents having the same content checksum.
        query = select(KnowledgeDocument).where(
            KnowledgeDocument.checksum == checksum
        )

        return self.db.scalars(query).first()

    def list_all(
        self,
        skip: int = 0,
        limit: int = 10,
    ) -> list[KnowledgeDocument]:

        query = (
            select(KnowledgeDocument)
            .order_by(KnowledgeDocument.created_at.desc())
            .offset(skip)
            .limit(limit)
        )

        return list(self.db.scalars(query).all())

    def update_status(
        self,
        document_id: UUID,
        new_status,
    ) -> KnowledgeDocument | None:

        document = self.get_by_id(document_id)

        if document is None:
            return None

        document.status = new_status

        self.db.commit()
        self.db.refresh(document)

        return document