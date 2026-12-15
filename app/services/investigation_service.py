# Why this service?
# - API handles HTTP requests.
# - Service handles business logic.
# - LangGraph handles AI orchestration.
# - PostgreSQL supplies incident information.


from uuid import UUID

from sqlalchemy.orm import Session

from app.agents.graph import create_incident_graph
from app.models.incident import Incident
from app.models.investigation import InvestigationRecord


class InvestigationService:
    def __init__(self, db: Session):
        # Store the database session for all service operations.
        self.db = db

    def investigate(self, incident_id: UUID):
        # 1. Fetch the incident from PostgreSQL.
        incident = (
            self.db.query(Incident)
            .filter(Incident.id == incident_id)
            .first()
        )

        # Stop if the incident does not exist.
        if not incident:
            return None

        # 2. Prepare the initial state for LangGraph.
        initial_state = {
            "incident_id": str(incident.id),
            "description": incident.description,
            "severity": incident.severity.value,
            "investigation_plan": {},
            "retrieved_evidence": [],
            "investigation": {},
            "recommendations": [],
            "final_report": "",
        }

        try:
            # 3. Create and execute the investigation workflow.
            graph = create_incident_graph(self.db)
            result = graph.invoke(initial_state)

            # 4. Extract the structured investigation result.
            investigation = result["investigation"]
            print("DEBUG BEFORE GUARD:", investigation.get("confidence"))

            # 5. Final safety guard before persisting the investigation.
            # Runbook evidence alone cannot confirm a root cause.
            if investigation.get("confidence") == "high":
                investigation["confidence"] = "medium"
                investigation["requires_human_review"] = True
                
            print("DEBUG AFTER GUARD:", investigation.get("confidence"))

            # 6. Save the investigation result in PostgreSQL.
            record = InvestigationRecord(
                incident_id=incident.id,
                probable_root_cause=investigation["probable_root_cause"],
                supporting_evidence=investigation["supporting_evidence"],
                impact=investigation["impact"],
                recommended_checks=investigation["recommended_checks"],
                confidence=investigation["confidence"],
                requires_human_review=investigation["requires_human_review"],
            )

            self.db.add(record)
            self.db.commit()
            self.db.refresh(record)

            # Return the investigation result to the API.
            return investigation

        except Exception:
            # Roll back database changes if persistence fails.
            self.db.rollback()
            raise

    def get_investigations(self, incident_id: UUID):
        # Return investigation history for the requested incident.
        return (
            self.db.query(InvestigationRecord)
            .filter(InvestigationRecord.incident_id == incident_id)
            .order_by(InvestigationRecord.created_at.desc())
            .all()
        )
