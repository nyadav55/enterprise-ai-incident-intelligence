
from uuid import UUID

import pytest

from app.models.investigation import InvestigationRecord
from app.services.investigation_service import InvestigationService


# Reusable fake result returned by our mocked LangGraph workflow.
def fake_workflow_result(confidence="medium"):
    return {
        "investigation": {
            "probable_root_cause": "Database connection pool is exhausted.",
            "supporting_evidence": [
                {
                    "document_title": "database_runbook",
                    "evidence": "Connection pool maximum size is too small.",
                }
            ],
            "impact": "Payment API is returning HTTP 500 errors.",
            "recommended_checks": [
                "Check active database connections.",
                "Review connection pool configuration.",
            ],
            "confidence": confidence,
            "requires_human_review": confidence != "high",
        },
        "review": {
            "approved": True,
            "evidence_valid": True,
            "hallucination_detected": False,
            "confidence": confidence,
            "review_comments": ["Evidence supports the preliminary finding."],
            "requires_human_review": confidence != "high",
        },
    }


# Create an incident using the existing authenticated API fixture.
def create_test_incident(authenticated_client):
    response = authenticated_client.post(
        "/api/v1/incidents/",
        json={
            "title": "Payment service unavailable",
            "description": "Payment API is returning HTTP 500 errors.",
            "severity": "CRITICAL",
            "source": "monitoring",
        },
    )

    assert response.status_code == 201, response.text
    return UUID(response.json()["id"])


def test_successful_investigation_and_reviewer_persistence(
    authenticated_client, db, monkeypatch
):
    incident_id = create_test_incident(authenticated_client)

    # Replace the real LangGraph workflow with a predictable fake.
    class FakeGraph:
        def invoke(self, initial_state):
            assert initial_state["incident_id"] == str(incident_id)
            return fake_workflow_result("medium")

    monkeypatch.setattr(
        "app.services.investigation_service.create_incident_graph",
        lambda db: FakeGraph(),
    )

    service = InvestigationService(db)
    result = service.investigate(incident_id)

    # Verify the API service returned investigation and reviewer results.
    assert result["investigation"]["confidence"] == "medium"
    assert result["review"]["approved"] is True
    assert result["review"]["evidence_valid"] is True

    # Verify the investigation was saved in PostgreSQL.
    saved_record = (
        db.query(InvestigationRecord)
        .filter(InvestigationRecord.incident_id == incident_id)
        .first()
    )

    assert saved_record is not None
    assert saved_record.probable_root_cause == (
        "Database connection pool is exhausted."
    )
    assert saved_record.review["approved"] is True
    assert saved_record.review["hallucination_detected"] is False


def test_high_confidence_is_downgraded(
    authenticated_client, db, monkeypatch
):
    incident_id = create_test_incident(authenticated_client)

    class FakeGraph:
        def invoke(self, initial_state):
            return fake_workflow_result("high")

    monkeypatch.setattr(
        "app.services.investigation_service.create_incident_graph",
        lambda db: FakeGraph(),
    )

    service = InvestigationService(db)
    result = service.investigate(incident_id)

    # The service safety guard must downgrade high confidence.
    assert result["investigation"]["confidence"] == "medium"
    assert result["investigation"]["requires_human_review"] is True

    # Verify the guarded result was persisted.
    saved_record = (
        db.query(InvestigationRecord)
        .filter(InvestigationRecord.incident_id == incident_id)
        .first()
    )

    assert saved_record.confidence == "medium"
    assert saved_record.requires_human_review is True


def test_investigation_returns_none_for_missing_incident(db, monkeypatch):
    # This ID does not belong to an existing incident.
    missing_id = UUID("00000000-0000-0000-0000-000000000001")

    def graph_should_not_run(db):
        pytest.fail("LangGraph should not run for a missing incident.")

    monkeypatch.setattr(
        "app.services.investigation_service.create_incident_graph",
        graph_should_not_run,
    )

    service = InvestigationService(db)

    assert service.investigate(missing_id) is None


def test_investigation_failure_rolls_back_database(
    authenticated_client, db, monkeypatch
):
    incident_id = create_test_incident(authenticated_client)

    class FakeGraph:
        def invoke(self, initial_state):
            raise RuntimeError("Simulated workflow failure")

    monkeypatch.setattr(
        "app.services.investigation_service.create_incident_graph",
        lambda db: FakeGraph(),
    )

    service = InvestigationService(db)

    with pytest.raises(RuntimeError, match="Simulated workflow failure"):
        service.investigate(incident_id)

    # No investigation record should have been persisted.
    saved_records = (
        db.query(InvestigationRecord)
        .filter(InvestigationRecord.incident_id == incident_id)
        .all()
    )

    assert saved_records == []


def test_get_investigation_history(authenticated_client, db, monkeypatch):
    incident_id = create_test_incident(authenticated_client)

    class FakeGraph:
        def invoke(self, initial_state):
            return fake_workflow_result("medium")

    monkeypatch.setattr(
        "app.services.investigation_service.create_incident_graph",
        lambda db: FakeGraph(),
    )

    service = InvestigationService(db)

    # Run the investigation twice to create two history records.
    service.investigate(incident_id)
    service.investigate(incident_id)

    history = service.get_investigations(incident_id)

    assert len(history) == 2
    assert all(record.incident_id == incident_id for record in history)
