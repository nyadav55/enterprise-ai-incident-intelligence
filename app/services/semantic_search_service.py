
# What this service does: It embeds the search query, 
# compares it against stored vectors using cosine distance, and returns the closest matching text chunks.

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models.document_chunk import DocumentChunk
from app.models.knowledge_document import (
    KnowledgeDocument,
    DocumentStatus,
)
from app.services.embedding_service import EmbeddingService


class SemanticSearchService:

    def __init__(self, db: Session):
        self.db = db
        self.embedding_service = EmbeddingService()

# search() — vector similarity search.

    def search(self, query: str, limit: int = 5):

        # Step 1: Convert the user's query into a vector.
        query_embedding = self.embedding_service.embed_texts(
            [query]
        )[0]

        # Step 2: Calculate cosine distance between the query
        # vector and stored document chunk embeddings.
        distance = DocumentChunk.embedding.cosine_distance(
            query_embedding
        ).label("distance")

        # Step 3: Retrieve the closest matching chunks.
        statement = (
            select(
                DocumentChunk,
                KnowledgeDocument.title,
                KnowledgeDocument.file_name,
                distance,
            )
            .join(
                KnowledgeDocument,
                DocumentChunk.document_id == KnowledgeDocument.id,
            )
            .where(
                KnowledgeDocument.status == DocumentStatus.PROCESSED,
                DocumentChunk.embedding.is_not(None),
                distance <= 0.40,
            )
            .order_by(distance)
            .limit(limit)
        )

        rows = self.db.execute(statement).all()

        # Step 4: Return matching text and similarity information.
        results = []

        for chunk, document_title, file_name, cosine_distance in rows:
            results.append({
                "document_id": str(chunk.document_id),
                "document_title": document_title,
                "file_name": file_name,
                "chunk_index": chunk.chunk_index,
                "content": chunk.content,
                "metadata": chunk.metadata_,
                "similarity": round(1 - float(cosine_distance), 4),
            })

        return {
            "query": query,
            "total_results": len(results),
            "results": results,
        }

# keyword_search() — PostgreSQL full-text search.

    def keyword_search(self, query: str, limit: int = 5):

        # Convert document content into searchable English terms.
        search_vector = func.to_tsvector(
            "english",
            DocumentChunk.content
        )

        # Convert the user's query into PostgreSQL search terms.
        search_query = func.plainto_tsquery(
            "english",
            query
        )

        # Calculate keyword relevance.
        keyword_score = func.ts_rank(
            search_vector,
            search_query
        ).label("keyword_score")

        # Retrieve documents containing matching keywords.
        statement = (
            select(
                DocumentChunk,
                KnowledgeDocument.title,
                KnowledgeDocument.file_name,
                keyword_score,
            )
            .join(
                KnowledgeDocument,
                DocumentChunk.document_id == KnowledgeDocument.id,
            )
            .where(
                KnowledgeDocument.status == DocumentStatus.PROCESSED,
                search_vector.op("@@")(search_query),
            )
            .order_by(keyword_score.desc())
            .limit(limit)
        )

        rows = self.db.execute(statement).all()

        results = []

        for chunk, title, file_name, score in rows:
            results.append({
                "document_id": str(chunk.document_id),
                "document_title": title,
                "file_name": file_name,
                "chunk_index": chunk.chunk_index,
                "content": chunk.content,
                "metadata": chunk.metadata_,
                "keyword_score": round(float(score), 4),
            })

        return {
            "query": query,
            "total_results": len(results),
            "results": results,
        }    

# Implement Reciprocal Rank Fusion (RRF).
#RRF combines the rankings from both searches without comparing their incompatible raw scores.
#Why did hybrid rank them equally? Both documents ranked first and second across the two retrieval methods, but in opposite orders.


    def hybrid_search(self, query: str, limit: int = 5):

        # Step 1: Run both retrieval methods.
        semantic_results = self.search(query, limit=limit)
        keyword_results = self.keyword_search(query, limit=limit)

        combined = {}
        k = 60

        # Step 2: Process semantic results.
        for rank, item in enumerate(semantic_results["results"], start=1):

            key = (item["document_id"], item["chunk_index"])

            combined[key] = {
                **item,
                "semantic_rank": rank,
                "keyword_rank": None,
                "retrieval_source": "semantic",
                "rrf_score": 1 / (k + rank),
            }

        # Step 3: Process keyword results.
        for rank, item in enumerate(keyword_results["results"], start=1):

            key = (item["document_id"], item["chunk_index"])

            if key in combined:
                combined[key]["keyword_rank"] = rank
                combined[key]["retrieval_source"] = "both"

                combined[key]["rrf_score"] += 1 / (k + rank)

            else:
                combined[key] = {
                    **item,
                    "semantic_rank": None,
                    "keyword_rank": rank,
                    "retrieval_source": "keyword",
                    "rrf_score": 1 / (k + rank),
                }

        # Step 4: Sort using combined RRF score.
        results = sorted(
            combined.values(),
            key=lambda item: item["rrf_score"],
            reverse=True,
        )

        # Step 5: Return final results.
        return {
            "query": query,
            "total_results": len(results),
            "results": results[:limit],
        }