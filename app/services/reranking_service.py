# Install the reranking library - We'll use Sentence Transformers with a small Cross-Encoder model.
# python -m pip install sentence-transformers
# Hybrid search finds candidate chunks.
# CrossEncoder evaluates each query against each candidate.
# Reranking puts the most relevant chunks first.

from functools import lru_cache
from sentence_transformers import CrossEncoder

@lru_cache(maxsize=1)
def get_reranking_model():
    # Load the model once and reuse it for subsequent requests.
    return CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")


class RerankingService:
    def __init__(self):
        self.model = get_reranking_model()

    def rerank(self, query: str, documents: list[dict]) -> list[dict]:
        if not documents:
            return []

        pairs = [
            (query, document["content"])
            for document in documents
        ]

        scores = self.model.predict(pairs)

        for document, score in zip(documents, scores):
            document["rerank_score"] = float(score)

        return sorted(
            documents,
            key=lambda item: item["rerank_score"],
            reverse=True,
        )