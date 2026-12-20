

import logging

from fastapi import FastAPI

# --------------------------------------------------
# 1. Configure application logging
# --------------------------------------------------

from app.core.logging_config import configure_logging

configure_logging()

logger = logging.getLogger("eaiirp")


# --------------------------------------------------
# 2. Import middleware
# --------------------------------------------------

from app.core.middleware import request_logging_middleware


# --------------------------------------------------
# 3. Import API routers
# --------------------------------------------------

from app.api.v1.incidents import router as incident_router
from app.api.v1.auth import router as auth_router
from app.api.v1.knowledge_documents import (
    router as knowledge_documents_router
)
from app.api.v1.rag import router as rag_router


# --------------------------------------------------
# 4. Create FastAPI application
# --------------------------------------------------

app = FastAPI(
    title="EAII - Enterprise AI Incident Intelligence",
    description="Agentic AI platform for incident investigation",
    version="0.1.0",
    swagger_ui_parameters={
        "persistAuthorization": True
    }
)


# --------------------------------------------------
# 5. Root endpoint
# --------------------------------------------------

@app.get("/")
def root():
    return {
        "message": "Enterprise AI Incident Intelligence Platform is running",
        "status": "healthy"
    }


# --------------------------------------------------
# 6. Health endpoint
# --------------------------------------------------

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "EAII",
        "version": "0.1.0",
    }


# --------------------------------------------------
# 7. Register HTTP logging middleware
# --------------------------------------------------

app.middleware("http")(request_logging_middleware)


# --------------------------------------------------
# 8. Register API routers
# --------------------------------------------------

app.include_router(
    incident_router,
    prefix="/api/v1",
)

app.include_router(
    auth_router,
    prefix="/api/v1",
)

app.include_router(
    knowledge_documents_router,
    prefix="/api/v1",
)

app.include_router(
    rag_router,
    prefix="/api/v1",
)


# --------------------------------------------------
# 9. Application startup log
# --------------------------------------------------

logger.info("EAII application initialized")
