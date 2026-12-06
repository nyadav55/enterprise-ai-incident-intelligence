


# FastAPI components for creating and validating API endpoints.
from fastapi import APIRouter, Depends, Query

# SQLAlchemy database session.
from sqlalchemy.orm import Session

# Existing database dependency.
from app.core.database import get_db

# Existing authentication dependency.
from app.core.dependencies import get_current_user

# User model for authenticated requests.
from app.models.user import User

# RAG service that performs retrieval and answer generation.
from app.services.rag_service import RAGService


# Create a router to group all RAG-related endpoints.
# The prefix means every endpoint starts with /rag.
router = APIRouter(
    prefix="/rag",
    tags=["RAG"]
)


@router.get("/ask")
def ask_rag(
    # User's question; must contain at least 3 characters.
    q: str = Query(..., min_length=3),

    # Number of evidence chunks to retrieve.
    # Minimum 1, maximum 10.
    limit: int = Query(5, ge=1, le=10),

    # Inject a database session for retrieving document chunks.
    db: Session = Depends(get_db),

    # Verify that the caller is authenticated.
    current_user: User = Depends(get_current_user),
):
    # Create the RAG service using the current database session.
    service = RAGService(db)

    # Retrieve evidence, generate an answer using Ollama,
    # and return the answer with its source citations.
    return service.generate_answer(
        query=q,
        limit=limit
    )
