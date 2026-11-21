

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class KnowledgeDocumentResponse(BaseModel):
    """
    Response returned after a document is uploaded successfully.
    """

    id: UUID
    title: str
    file_name: str
    file_type: str
    file_size: int
    checksum: str
    version: int
    status: str
    created_at: datetime

    # Allows Pydantic to read values directly from SQLAlchemy objects.
    model_config = ConfigDict(from_attributes=True)
