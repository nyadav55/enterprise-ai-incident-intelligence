# Update model registration

from app.models.incident import Incident
from app.models.user import User, UserRole

# Register the model with SQLAlchemy.
from app.models.investigation import InvestigationRecord

# Knowledge-base models
from app.models.knowledge_document import KnowledgeDocument, DocumentStatus
from app.models.document_chunk import DocumentChunk

# Expose models for Alembic and other application modules.
__all__ = [
    "Incident",
    "User",
    "UserRole",
    "InvestigationRecord",
    "KnowledgeDocument",
    "DocumentStatus",
    "DocumentChunk",
]
