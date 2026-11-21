# Why batch processing? 
# If a runbook generates 100 chunks, we send four requests of 32, 32, 32 and 4 chunks instead of 100 individual requests.


import json
import logging
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


logger = logging.getLogger("eaiirp")


class EmbeddingService:
    """
    Generates text embeddings using the local Ollama API.

    Uses batch requests to avoid sending one HTTP request per chunk.
    """

    def __init__(
        self,
        model: str = "nomic-embed-text",
        base_url: str = "http://localhost:11434",
        batch_size: int = 32,
    ):
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.batch_size = batch_size

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        all_embeddings = []

        # Process chunks in manageable batches.
        for start in range(0, len(texts), self.batch_size):
            batch = texts[start:start + self.batch_size]

            payload = {
                "model": self.model,
                "input": batch,
            }

            request = Request(
                url=f"{self.base_url}/api/embed",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )

            try:
                with urlopen(request, timeout=120) as response:
                    result = json.loads(response.read().decode("utf-8"))

            except (HTTPError, URLError, TimeoutError) as exc:
                logger.exception("Ollama embedding request failed")
                raise RuntimeError(
                    "Could not generate embeddings using Ollama"
                ) from exc

            embeddings = result.get("embeddings", [])

            if len(embeddings) != len(batch):
                raise RuntimeError(
                    "Ollama returned an unexpected number of embeddings"
                )

            for embedding in embeddings:
                if len(embedding) != 768:
                    raise ValueError(
                        f"Expected 768 dimensions, received {len(embedding)}"
                    )

            all_embeddings.extend(embeddings)

        return all_embeddings
