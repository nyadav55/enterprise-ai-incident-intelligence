
from app.core.database import SessionLocal
from app.agents.graph import create_incident_graph

# Run python test_langgraph.py
# We want to see:
# - All five investigation sections.
# - No incomplete final section.
# - Evidence references such as [Source 1].
# - A confidence level.
# - Successful LangGraph execution.

# Architecture lesson: RAG supplies evidence; the LLM interprets it; 
# Pydantic validates the output structure. These are three different responsibilities.

# Create a database session.
db = SessionLocal()

try:
    # Build the LangGraph workflow.
    graph = create_incident_graph(db)
    print("\n========== GRAPH STRUCTURE ==========")
    print(graph.get_graph().draw_mermaid())
    # Initial incident state.
    initial_state = {
        "incident_id": "INC-1001",
        "description": "Database connection pool exhaustion",
        "severity": "Critical",
        "retrieved_evidence": [],
        "investigation": "",
        "recommendations": [],
        "final_report": ""
    }

    # Execute the workflow.
    result = graph.invoke(initial_state)

    print("\n========== DEBUG INFORMATION ==========")
    print("Result keys:", list(result.keys()))
    print("Investigation value:", repr(result.get("investigation")))
    # print("Investigation length:", len(result.get("investigation", "")))
    print("\nStructured investigation:")
    print(result["investigation"])

    print("\nRoot cause:")
    print(result["investigation"]["probable_root_cause"]) # string

    print("\nConfidence:")
    print(result["investigation"]["confidence"]) # high, medium, or low

    print("\nHuman review required:")
    print(result["investigation"]["requires_human_review"]) # boolean

    # Display incident information.
    print("\nIncident ID:", result["incident_id"])
    print("Severity:", result["severity"])
    print("Evidence count:", len(result["retrieved_evidence"]))

    # Display retrieved evidence.
    for evidence in result["retrieved_evidence"]:
        print("\nDocument:", evidence["document_title"])
        print("Content:", evidence["content"][:200])

    # Display investigation once, after all evidence.
    print("\n========== INVESTIGATION ==========")
    print(result["investigation"])

finally:
    # Always close the database session.
    db.close()
