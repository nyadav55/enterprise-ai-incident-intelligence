# Why this service?
# - API handles HTTP requests.
# - Service handles business logic.
# - LangGraph handles AI orchestration.
# - PostgreSQL supplies incident information.

from uuid import UUID
from sqlalchemy.orm import Session

from app.agents.graph import create_incident_graph
from app.models.incident import Incident


class InvestigationService:

    def __init__(self, db: Session):
        self.db = db

    def investigate(self, incident_id: UUID):

        # Fetch the incident from PostgreSQL.
        incident = self.db.query(Incident).filter(
            Incident.id == incident_id
        ).first()

        # Stop if the incident does not exist.
        if not incident:
            return None

        # Build the initial state required by LangGraph.
        initial_state = {
            "incident_id": str(incident.id),
            "description": incident.description,
            "severity": incident.severity.value,
            "retrieved_evidence": [],
            "investigation": {},
            "recommendations": [],
            "final_report": "",
        }

        # Execute the investigation workflow.
        graph = create_incident_graph(self.db)
        result = graph.invoke(initial_state)

        # Return the structured investigation result.
        return result["investigation"]