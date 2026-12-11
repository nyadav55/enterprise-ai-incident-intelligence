# Instead of returning only db_runbook, the LLM must provide the document name and the relevant evidence.

# This changes the expected JSON structure, so Ollama must be tested again.

from pydantic import BaseModel, Field, ConfigDict
from typing import Literal

class EvidenceReference(BaseModel):
    # Original document used by the investigation
    document_title: str

    # Specific evidence or section supporting the finding
    evidence: str


class InvestigationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    probable_root_cause: str
    supporting_evidence: list[EvidenceReference]
    impact: str
    recommended_checks: list[str]
    confidence: Literal["high", "medium", "low"]
    requires_human_review: bool