

import hashlib
import logging
from pathlib import Path
from uuid import UUID, uuid4
from fastapi import HTTPException, UploadFile, status

from app.models.knowledge_document import KnowledgeDocument, DocumentStatus
from app.repositories.knowledge_document_repository import (
    KnowledgeDocumentRepository,
)

document_id = uuid4()

logger = logging.getLogger("eaiirp")

# Store files inside the project, not in the public API directory.
STORAGE_DIR = Path("storage/knowledge_base")

# Initial upload policy: PDF and plain-text documents only.
ALLOWED_EXTENSIONS = {".pdf", ".txt"}

# Maximum permitted upload size: 10 MB.
MAX_FILE_SIZE = 10 * 1024 * 1024

# Read the upload in smaller blocks to avoid loading large files at once.
CHUNK_SIZE = 1024 * 1024


class DocumentIngestionService:
    """
    Validates uploaded documents, stores original files,
    and saves document metadata in PostgreSQL.
    """

    def __init__(self, repository: KnowledgeDocumentRepository):
        self.repository = repository

    async def upload_document(
        self,
        file: UploadFile,
        title: str,
        uploaded_by: UUID,
    ) -> KnowledgeDocument:

        # 1. Validate the filename and extension.
        original_name = Path(file.filename or "").name

        if not original_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A valid filename is required",
            )

        extension = Path(original_name).suffix.lower()

        if extension not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only PDF and TXT files are supported",
            )

        # 2. Read the file in blocks and calculate SHA-256.
        STORAGE_DIR.mkdir(parents=True, exist_ok=True)

        checksum = hashlib.sha256()
        temporary_path = None
        file_size = 0

        try:
            # Temporary file is stored in the same directory so
            # the final rename can be atomic on the same filesystem.
            import tempfile

            with tempfile.NamedTemporaryFile(
                mode="wb",
                dir=STORAGE_DIR,
                prefix=".upload_",
                suffix=".tmp",
                delete=False,
            ) as temp_file:

                temporary_path = Path(temp_file.name)

                while True:
                    block = await file.read(CHUNK_SIZE)

                    if not block:
                        break

                    file_size += len(block)

                    # Stop immediately when the upload exceeds 10 MB.
                    if file_size > MAX_FILE_SIZE:
                        raise HTTPException(
                            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                            detail="Maximum upload size is 10 MB",
                        )

                    checksum.update(block)
                    temp_file.write(block)

            # 3. Reject empty files.
            if file_size == 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Empty files cannot be uploaded",
                )

            checksum_value = checksum.hexdigest()

            # 4. Check whether identical content already exists.
            existing = self.repository.get_by_checksum(checksum_value)

            if existing:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="This document has already been uploaded",
                )

            # 5. Generate a unique storage filename.
            # Never use the original filename as the physical path.
            document_id = UUID(int=__import__("uuid").uuid4().int)
            safe_filename = f"{document_id}{extension}"
            final_path = STORAGE_DIR / safe_filename

            document = KnowledgeDocument(
                id=document_id,
                title=title,
                file_name=original_name,
                file_type=extension.lstrip("."),
                file_path=str(final_path),
                file_size=file_size,
                checksum=checksum_value,
                version=1,
                status=DocumentStatus.UPLOADED,
                uploaded_by=uploaded_by,
            )

            # 6. Move the validated temporary file into final storage.
            temporary_path.replace(final_path)

            try:
                # 7. Persist metadata in PostgreSQL.
                return self.repository.create(document)

            except Exception:
                # If database persistence fails, remove the stored file.
                final_path.unlink(missing_ok=True)
                raise

        except HTTPException:
            raise

        except Exception:
            logger.exception("Document upload failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Document upload failed",
            )

        finally:
            # Always remove any unfinished temporary upload.
            if temporary_path and temporary_path.exists():
                temporary_path.unlink(missing_ok=True)

            # Release the uploaded file handle.
            await file.close()
