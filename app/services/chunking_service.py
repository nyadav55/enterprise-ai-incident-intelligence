# Initial configuration:
# Setting	Value
# Chunk size	1,000 characters
# Overlap	150 characters
# Embedding dimensions	768
# Page metadata	Preserved

class ChunkingService:
    """
    Splits extracted document text into smaller overlapping sections.

    Overlap preserves context when a relevant paragraph crosses
    the boundary between two chunks.
    """

    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 150,
    ):
        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive")

        if chunk_overlap < 0 or chunk_overlap >= chunk_size:
            raise ValueError(
                "chunk_overlap must be non-negative and smaller than chunk_size"
            )

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def create_chunks(self, pages: list[dict]) -> list[dict]:
        chunks = []
        chunk_index = 0

        for page in pages:
            text = page["text"].strip()
            start = 0

            while start < len(text):
                end = min(start + self.chunk_size, len(text))

                # Prefer ending at a word boundary.
                if end < len(text):
                    boundary = text.rfind(" ", start, end)

                    if boundary > start:
                        end = boundary

                content = text[start:end].strip()

                if content:
                    chunks.append({
                        "chunk_index": chunk_index,
                        "content": content,
                        "metadata": {
                            "page_number": page["page_number"],
                        },
                    })
                    chunk_index += 1

                if end >= len(text):
                    break

                # Move backwards to preserve context between chunks.
                start = max(0, end - self.chunk_overlap)

        return chunks
