# - TypedDict: Defines what information moves between LangGraph nodes.
# - Pydantic BaseModel: Validates the structure and values returned by the LLM.

from typing import TypedDict, Any

# Shared state used by all LangGraph workflow nodes.
class IncidentState(TypedDict):

    # Original incident information.
    incident_id: str
    description: str
    severity: str
    # Investigation plan created by the Planner Agent.
    investigation_plan: dict[str, Any]

    # Evidence retrieved from the knowledge base.
    retrieved_evidence: list[dict[str, Any]]

    # Findings produced during investigation.
    investigation: dict[str, Any]
    
    # Connect Reviewer Agent to LangGraph.
    review: dict[str, Any]

    # Proposed actions to resolve the incident.
    recommendations: list[str]

    # Final investigation report.
    final_report: str

    