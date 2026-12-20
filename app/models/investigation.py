# Save investigation results in PostgreSQL.

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    Boolean, DateTime, ForeignKey, String, Text
)

# JSONB ("JSON binary") is a data type—most that stores JSON data in a decomposed binary format rather than plain text.
# Why JSONB? Evidence and recommended checks are lists of structured data. 
# PostgreSQL JSONB stores them without needing separate tables.

from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class InvestigationRecord(Base):
    __tablename__ = "investigation_results"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid4
    )

    incident_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("incidents.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    probable_root_cause: Mapped[str] = mapped_column(Text, nullable=False)
    supporting_evidence: Mapped[list] = mapped_column(JSONB, nullable=False)
    impact: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_checks: Mapped[list] = mapped_column(JSONB, nullable=False)
    confidence: Mapped[str] = mapped_column(String(10), nullable=False)
    requires_human_review: Mapped[bool] = mapped_column(Boolean, nullable=False)
        # Store Reviewer Agent output as structured JSON.
    review: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True
    )
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )