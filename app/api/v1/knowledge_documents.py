


from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    UploadFile,
    status,
    Query,
)
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import require_roles
from app.models.user import User, UserRole
from app.repositories.knowledge_document_repository import (
    KnowledgeDocumentRepository,
)
from app.schemas.knowledge_document import KnowledgeDocumentResponse
from app.services.document_ingestion_service import DocumentIngestionService
from uuid import UUID
from app.services.document_processing_service import (
    DocumentProcessingService,
)
from app.services.semantic_search_service import SemanticSearchService

router = APIRouter(
    prefix="/knowledge-documents",
    tags=["Knowledge Documents"],
)


# Create the ingestion service separately for each API request.
def get_document_ingestion_service(
    db: Session = Depends(get_db),
) -> DocumentIngestionService:

    # Repository handles PostgreSQL operations.
    repository = KnowledgeDocumentRepository(db)

    # Service handles upload validation and business rules.
    return DocumentIngestionService(repository)


# Upload a knowledge-base document.
@router.post(
    "/upload",
    response_model=KnowledgeDocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_knowledge_document(
    file: UploadFile = File(...),
    title: str = Form(..., min_length=1, max_length=255),
    service: DocumentIngestionService = Depends(
        get_document_ingestion_service
    ),
    current_user: User = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.INCIDENT_MANAGER,
        )
    ),
):
    # Use the authenticated user's UUID.
    # Never accept uploaded_by from the client.
    return await service.upload_document(
        file=file,
        title=title,
        uploaded_by=current_user.id,
    )


# Process an uploaded document.
@router.post(
    "/{document_id}/process",
    status_code=status.HTTP_200_OK,
)
def process_knowledge_document(
    document_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.INCIDENT_MANAGER,
        )
    ),
):
    # Create the processing orchestrator using the request's DB session.
    service = DocumentProcessingService(db)

    # Extract, chunk, embed and persist the document.
    return service.process_document(document_id)

# Search uploaded knowledge documents by semantic meaning.
@router.get("/search")
def search_knowledge_documents(
    q: str = Query(..., min_length=3, max_length=500),
    limit: int = Query(default=5, ge=1, le=20),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.INCIDENT_MANAGER,
        )
    ),
):
    service = SemanticSearchService(db)
    return service.search(q, limit)    

@router.get("/search/keyword")
def search_keyword(
    q: str = Query(..., min_length=3, max_length=500),
    limit: int = Query(default=5, ge=1, le=20),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.INCIDENT_MANAGER,
        )
    ),
):
    service = SemanticSearchService(db)
    return service.keyword_search(q, limit)

# hybrid search through FastAPI

@router.get("/search/hybrid")
def search_hybrid(
    q: str = Query(..., min_length=3, max_length=500),
    limit: int = Query(default=5, ge=1, le=20),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.INCIDENT_MANAGER,
        )
    ),
):
    service = SemanticSearchService(db)
    return service.hybrid_search(q, limit)        