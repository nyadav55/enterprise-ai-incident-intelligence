# Update model registration

from app.models.incident import Incident
from app.models.user import User, UserRole

# Knowledge-base models
from app.models.knowledge_document import KnowledgeDocument, DocumentStatus
from app.models.document_chunk import DocumentChunk

# Expose models for Alembic and other application modules.
__all__ = [
    "Incident",
    "User",
    "UserRole",
    "KnowledgeDocument",
    "DocumentStatus",
    "DocumentChunk",
]
