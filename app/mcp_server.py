

from mcp.server.fastmcp import FastMCP
from sqlalchemy.orm import Session
from uuid import UUID

from app.core.database import SessionLocal
from app.models.incident import Incident
from app.services.semantic_search_service import SemanticSearchService
from app.models.investigation import InvestigationRecord

# Initialize the EAIIRP MCP server.
mcp = FastMCP("EAIIRP Incident Intelligence")


# MCP TOOL 1: Read incident details.
@mcp.tool()
def get_incident_details(incident_id: str) -> dict:
    """
    Retrieve incident details using its UUID.
    This tool is read-only.
    """

    db: Session = SessionLocal()

    try:
        # Convert the supplied ID into a UUID.
        incident_uuid = UUID(incident_id)

        # Fetch the incident from PostgreSQL.
        incident = (
            db.query(Incident)
            .filter(Incident.id == incident_uuid)
            .first()
        )

        if not incident:
            return {"error": "Incident not found"}

        # Return selected incident information.
        return {
            "incident_id": str(incident.id),
            "title": incident.title,
            "description": incident.description,
            "severity": incident.severity.value,
            "status": incident.status.value,
            "source": incident.source,
            "created_at": incident.created_at.isoformat(),
        }

    except ValueError:
        return {"error": "Invalid incident UUID"}

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()

# MCP TOOL 2: search_knowledge_base
@mcp.tool()
def search_knowledge_base(query: str, limit: int = 5) -> dict:
    """
    Search the knowledge base using hybrid semantic and keyword search.
    Returns relevant runbook evidence.
    This tool is read-only.
    """

    # Validate the search input.
    if not isinstance(query, str) or not query.strip():
        return {"error": "Search query must be a non-empty string"}

    if limit < 1 or limit > 10:
        return {"error": "Limit must be between 1 and 10"}

    db = SessionLocal()

    try:
        # Reuse the existing hybrid RAG search service.
        search_service = SemanticSearchService(db)

        results = search_service.hybrid_search(
            query=query,
            limit=limit,
        )

        return {
            "query": query,
            "total_results": len(results),
            "results": results,
        }

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()

# MCP TOOL 3: Retrieve investigation history.
@mcp.tool()
def get_investigation_history(incident_id: str) -> dict:
    """
    Retrieve previous investigation results for an incident.
    Returns the investigation history, newest first.
    This tool is read-only.
    """

    db: Session = SessionLocal()

    try:
        # Validate the incident UUID.
        incident_uuid = UUID(incident_id)

        # Verify that the incident exists.
        incident = (
            db.query(Incident)
            .filter(Incident.id == incident_uuid)
            .first()
        )

        if not incident:
            return {"error": "Incident not found"}

        # Retrieve investigation records, newest first.
        records = (
            db.query(InvestigationRecord)
            .filter(
                InvestigationRecord.incident_id == incident_uuid
            )
            .order_by(InvestigationRecord.created_at.desc())
            .all()
        )

        # Convert database records into JSON-friendly dictionaries.
        investigations = []

        for record in records:
            investigations.append({
                "investigation_id": str(record.id),
                "probable_root_cause": record.probable_root_cause,
                "supporting_evidence": record.supporting_evidence,
                "impact": record.impact,
                "recommended_checks": record.recommended_checks,
                "confidence": record.confidence,
                "requires_human_review": record.requires_human_review,
                "created_at": record.created_at.isoformat(),
            })

        return {
            "incident_id": str(incident_uuid),
            "total_investigations": len(investigations),
            "investigations": investigations,
        }

    except ValueError:
        return {"error": "Invalid incident UUID"}

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()        

# Start the MCP server.
if __name__ == "__main__":
    mcp.run()
