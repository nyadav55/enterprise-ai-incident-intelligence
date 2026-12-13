# Create the first workflow node: Evidence Retrieval
# Objective: When an incident enters the workflow, the first node should retrieve relevant evidence from our existing knowledge base.
# Now let's connect LangGraph to your existing RAG implementation.


from sqlalchemy.orm import Session

from app.agents.state import IncidentState
from app.services.semantic_search_service import SemanticSearchService
from app.services.llm_provider import OllamaProvider
from app.schemas.investigation import InvestigationResult

# NODE 1: Retrieve relevant incident evidence.
def create_retrieve_evidence_node(db: Session):

    def retrieve_evidence(state: IncidentState) -> dict:

        search_service = SemanticSearchService(db)

        # Include incident title and description for better retrieval.
        query = f"""
        Incident: {state.get('title', '')}
        Description: {state['description']}
        Severity: {state['severity']}
        """

        results = search_service.hybrid_search(
            query=query,
            limit=5
        )

        print("DEBUG: Retrieval result type:", type(results))
        print("DEBUG: Retrieval result count:", len(results))
        print("DEBUG: Retrieval results:", results)

        return {
            "retrieved_evidence": results
        }

    return retrieve_evidence


# NODE 2: Investigate incident using retrieved evidence.
def create_investigation_node():
    llm_provider = OllamaProvider()

    def investigate_incident(state: IncidentState):
        evidence = state.get("retrieved_evidence", [])

        # Do not ask the LLM to guess when no evidence exists.
        if not evidence:
            investigation = InvestigationResult(
                probable_root_cause="Insufficient evidence to identify the root cause.",
                supporting_evidence=[],
                impact="Unknown; further investigation is required.",
                recommended_checks=[
                    "Collect application logs and infrastructure metrics.",
                    "Retrieve relevant runbooks and historical incidents."
                ],
                confidence="low",
                requires_human_review=True
            )
            return {"investigation": investigation.model_dump()}

        evidence_context = "\n\n".join(
            [
                f"Evidence {i + 1}: {item.get('document_title', 'Unknown document')}\n"
                f"{item.get('content', '')[:1200]}"
                for i, item in enumerate(evidence[:5])
            ]
        )

        prompt = f"""
You are an enterprise production incident investigator.

Analyze the incident using only the evidence provided.
Do not invent facts. Clearly distinguish confirmed facts from hypotheses.

Incident ID: {state['incident_id']}
Severity: {state['severity']}
Description: {state['description']}

Retrieved evidence:
{evidence_context}

Return a structured investigation matching the required JSON schema.

Rules:
- probable_root_cause must always describe a technical cause,
  never a confidence label such as low, medium, or high.
- confidence must contain only high, medium, or low.
- If the exact cause is unverified, describe it as a hypothesis
- A runbook describing symptoms is not proof of the actual root cause.
- Use low confidence when only symptoms are available.
- Use medium confidence when evidence suggests a cause but does not verify it.
- Use high confidence only when logs, metrics, or direct diagnostic evidence confirm it.
- Keep every field concise and specific.
- supporting_evidence must contain document_title and evidence.
- Include only evidence actually present in the retrieved context.
- Do not invent document names or evidence.
- Do not treat multiple chunks from the same document as
  independent evidence.
- Do not claim a root cause is confirmed unless the evidence
  directly proves it.
- If evidence contains only symptoms or troubleshooting
  recommendations, use medium or low confidence.
- Use high confidence only when direct evidence confirms
  the root cause.
- impact must describe the actual technical or business
  consequences. Do not return only a severity label.
- Set requires_human_review to true when verification
  is still needed.
- Return valid JSON only. Do not include Markdown fences.
"""

        investigation_json = llm_provider.generate(
            prompt,
            response_format=InvestigationResult.model_json_schema()
        )

        # Validate the JSON returned by Ollama.
        investigation = InvestigationResult.model_validate_json(
            investigation_json
        )
        print("BEFORE SAFETY:", investigation.confidence)

        if investigation.confidence == "high":
            investigation.confidence = "medium"
            investigation.requires_human_review = True

        print("AFTER SAFETY:", investigation.confidence)

        # Safety rule: Runbook evidence alone cannot confirm a root cause.
        evidence_text = " ".join(
            item.get("content", "")
            for item in evidence
        ).lower()

        direct_diagnostic_indicators = [
            "error log",
            "stack trace",
            "observed metric",
            "measured value",
            "diagnostic output",
            "connection count",
            "actual connection count",
        ]

        has_direct_diagnostic_evidence = any(
            indicator in evidence_text
            for indicator in direct_diagnostic_indicators
        )
        # Safety guard: Current RAG sources are runbook documents.
        # Runbook instructions alone cannot establish a confirmed root cause.
        # if (
        #     investigation.confidence == "high"
        #     and not has_direct_diagnostic_evidence
        # ):
        #     investigation.confidence = "medium"
        #     investigation.requires_human_review = True


        return {"investigation": investigation.model_dump()}

    return investigate_incident