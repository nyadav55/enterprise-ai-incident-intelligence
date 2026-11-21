


from app.services.chunking_service import ChunkingService
from app.services.embedding_service import EmbeddingService
from app.services.document_extraction_service import DocumentExtractionService


def test_chunking_creates_overlapping_chunks():
    service = ChunkingService(chunk_size=100, chunk_overlap=20)

    pages = [{
        "page_number": 1,
        "text": "Database connection failure. " * 20,
    }]

    chunks = service.create_chunks(pages)

    assert len(chunks) > 1
    assert chunks[0]["metadata"]["page_number"] == 1
    assert all(chunk["content"] for chunk in chunks)


def test_embedding_service_empty_input():
    service = EmbeddingService()

    assert service.embed_texts([]) == []


def test_chunking_rejects_invalid_overlap():
    try:
        ChunkingService(chunk_size=100, chunk_overlap=100)
        assert False, "Expected ValueError"
    except ValueError:
        assert True
