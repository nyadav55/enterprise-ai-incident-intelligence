# Why page numbers matter: When the incident investigation agent retrieves information from a runbook, 
# it should be able to identify the source document and page.

from pathlib import Path

import pymupdf


class DocumentExtractionService:
    """
    Extracts text from PDF and TXT knowledge-base documents.

    Each extracted page retains its page number so RAG
    responses can cite the original source.
    """

    def extract(self, file_path: str, file_type: str) -> list[dict]:
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(f"Document not found: {path}")

        if file_type.lower() == "pdf":
            return self._extract_pdf(path)

        if file_type.lower() == "txt":
            return self._extract_txt(path)

        raise ValueError(f"Unsupported document type: {file_type}")

    def _extract_pdf(self, path: Path) -> list[dict]:
        pages = []

        # Open the PDF and extract each page separately.
        with pymupdf.open(path) as document:
            for page_number, page in enumerate(document, start=1):
                text = page.get_text("text").strip()

                if text:
                    pages.append({
                        "page_number": page_number,
                        "text": text,
                    })

        if not pages:
            raise ValueError(
                "No extractable text found. The PDF may be scanned "
                "and require OCR."
            )

        return pages

    def _extract_txt(self, path: Path) -> list[dict]:
        # utf-8-sig also handles UTF-8 text files with a BOM.
        text = path.read_text(encoding="utf-8-sig").strip()

        if not text:
            raise ValueError("The text document contains no readable text.")

        return [{
            "page_number": 1,
            "text": text,
        }]
