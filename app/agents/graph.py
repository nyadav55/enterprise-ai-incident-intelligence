# Connect the node into a LangGraph workflow
# Now we'll create the graph that controls execution.

# - StateGraph: Creates a stateful workflow.
# - add_node(): Registers a Python function.
# - add_edge(): Defines execution order.
# - compile(): Builds an executable graph.


from langgraph.graph import StateGraph, START, END

from app.agents.state import IncidentState
from app.agents.nodes import (
    create_retrieve_evidence_node,
    create_investigation_node
)


# Build the incident investigation workflow.
def create_incident_graph(db):

    # Create graph using shared incident state.
    workflow = StateGraph(IncidentState)

    # Node 1: Retrieve relevant evidence.
    workflow.add_node(
        "retrieve_evidence",
        create_retrieve_evidence_node(db)
    )

    # Node 2: Investigate incident using retrieved evidence.
    workflow.add_node(
        "investigate_incident",
        create_investigation_node()
    )

    # Define execution sequence.
    workflow.add_edge(START, "retrieve_evidence")
    workflow.add_edge("retrieve_evidence", "investigate_incident")
    workflow.add_edge("investigate_incident", END)

    # Compile graph.
    return workflow.compile()
