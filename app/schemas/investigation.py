# Instead of returning only db_runbook, the LLM must provide the document name and the relevant evidence.

# This changes the expected JSON structure, so Ollama must be tested again.


from pydantic import BaseModel, Field, ConfigDict
from typing import Literal


class EvidenceReference(BaseModel):
    # Original knowledge document used by the investigation.
    document_title: str

    # Specific evidence supporting the finding.
    evidence: str

    # Source traceability fields populated from retrieval results.
    document_id: str | None = None
    file_name: str | None = None
    chunk_index: int | None = None
    similarity: float | None = None

class InvestigationPlan(BaseModel):
    """Structured plan generated before incident investigation."""

    investigation_steps: list[str] # What should be investigated?
    required_evidence: list[str]   # What information is needed?
    investigation_focus: str       # What technical area deserves attention?

class InvestigationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    probable_root_cause: str = Field(
        description="Probable root cause based only on retrieved evidence."
    )

    supporting_evidence: list[EvidenceReference]

    impact: str

    recommended_checks: list[str]

    confidence: Literal["high", "medium", "low"]

    requires_human_review: bool
