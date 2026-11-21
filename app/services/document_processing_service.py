
# This service is the orchestrator. It connects your existing services.

import logging
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import delete, update
from sqlalchemy.orm import Session

from app.models.knowledge_document import (
    KnowledgeDocument,
    DocumentStatus,
)
from app.models.document_chunk import DocumentChunk

from app.services.document_extraction_service import (
    DocumentExtractionService,
)
from app.services.chunking_service import ChunkingService
from app.services.embedding_service import EmbeddingService


logger = logging.getLogger("eaiirp")


class DocumentProcessingService:
    """
    Orchestrates document extraction, chunking, embedding
    generation and database persistence.
    """

    def __init__(self, db: Session):
        self.db = db

        # Reuse the services we already built.
        self.extraction_service = DocumentExtractionService()
        self.chunking_service = ChunkingService()
        self.embedding_service = EmbeddingService()

    def process_document(self, document_id: UUID) -> dict:

        # 1. Find the document.
        document = self.db.get(KnowledgeDocument, document_id)

        if document is None:
            raise HTTPException(
                status_code=404,
                detail="Knowledge document not found",
            )

        # Prevent reprocessing already completed documents.
        if document.status == DocumentStatus.PROCESSED:
            raise HTTPException(
                status_code=409,
                detail="Document has already been processed",
            )

        # Only UPLOADED or FAILED documents can start processing.
        # This conditional update also prevents two requests from
        # claiming the same document at the same time.
        claim_statement = (
            update(KnowledgeDocument)
            .where(
                KnowledgeDocument.id == document_id,
                KnowledgeDocument.status.in_([
                    DocumentStatus.UPLOADED,
                    DocumentStatus.FAILED,
                ]),
            )
            .values(status=DocumentStatus.PROCESSING)
        )

        claim_result = self.db.execute(claim_statement)

        # Persist PROCESSING status separately.
        self.db.commit()

        if claim_result.rowcount != 1:
            raise HTTPException(
                status_code=409,
                detail="Document is already being processed or cannot be processed",
            )

        try:
            # 2. Extract text from the source file.
            pages = self.extraction_service.extract(
                file_path=document.file_path,
                file_type=document.file_type,
            )

            # 3. Divide extracted text into chunks.
            chunks = self.chunking_service.create_chunks(pages)

            if not chunks:
                raise ValueError(
                    "Document extraction produced no chunks"
                )

            # 4. Extract chunk text for embedding generation.
            texts = [
                chunk["content"]
                for chunk in chunks
            ]

            # 5. Generate embeddings using local Ollama.
            embeddings = self.embedding_service.embed_texts(texts)

            if len(embeddings) != len(chunks):
                raise ValueError(
                    "Chunk and embedding counts do not match"
                )

            # 6. Prepare database records.
            chunk_records = []

            for chunk, embedding in zip(chunks, embeddings):

                chunk_records.append(
                    DocumentChunk(
                        document_id=document_id,
                        chunk_index=chunk["chunk_index"],
                        content=chunk["content"],
                        metadata_=chunk["metadata"],
                        embedding=embedding,
                    )
                )

            # 7. Start the persistence transaction.
            # Remove old chunks in case a FAILED document
            # is being retried after an earlier attempt.
            self.db.execute(
                delete(DocumentChunk).where(
                    DocumentChunk.document_id == document_id
                )
            )

            # Add all newly generated chunks.
            self.db.add_all(chunk_records)

            # Update the document status in the SAME transaction.
            document = self.db.get(
                KnowledgeDocument,
                document_id,
            )

            if document is None:
                raise ValueError(
                    "Document disappeared during processing"
                )

            document.status = DocumentStatus.PROCESSED

            # Commit all chunks and final status together.
            self.db.commit()

            # 8. Return processing summary.
            return {
                "document_id": str(document_id),
                "status": DocumentStatus.PROCESSED.value,
                "total_chunks": len(chunks),
                "total_embeddings": len(embeddings),
            }

        except Exception as exc:

            # Roll back any partial chunk persistence.
            self.db.rollback()

            # Mark document as FAILED in a separate transaction.
            try:
                self.db.execute(
                    update(KnowledgeDocument)
                    .where(KnowledgeDocument.id == document_id)
                    .values(status=DocumentStatus.FAILED)
                )

                self.db.commit()

            except Exception:
                self.db.rollback()
                logger.exception(
                    "Could not update document status to FAILED"
                )

            # Log the actual failure for troubleshooting.
            logger.exception(
                "Document processing failed: %s",
                document_id,
            )

            # Preserve API errors; wrap other errors.
            if isinstance(exc, HTTPException):
                raise

            raise HTTPException(
                status_code=500,
                detail="Document processing failed. Check application logs.",
            ) from exc