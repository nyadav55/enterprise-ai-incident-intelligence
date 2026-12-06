

import requests

from app.services.semantic_search_service import SemanticSearchService


class RAGService:

    def __init__(self, db):
        self.db = db
        self.search_service = SemanticSearchService(db)

        self.ollama_url = "http://localhost:11434/api/chat"
        self.model = "qwen2.5:3b"

    def generate_answer(self, query: str, limit: int = 5):

        # Step 1: Retrieve relevant document chunks.
        search_results = self.search_service.hybrid_search(
            query=query,
            limit=limit
        )

        # Step 2: Handle missing evidence.
        if not search_results:
            return {
                "question": query,
                "answer": "I could not find relevant evidence in the knowledge base.",
                "citations": [],
                "grounded": False
            }

        # Step 3: Prepare evidence with source references.
        context_parts = []
        citations = []

        for index, result in enumerate(search_results, start=1):

            context_parts.append(
                f"[Source {index}]\n"
                f"Document: {result['document_title']}\n"
                f"Content: {result['content']}"
            )

            citations.append({
                "source_id": index,
                "document_id": result["document_id"],
                "document_title": result["document_title"],
                "file_name": result["file_name"],
                "chunk_index": result["chunk_index"],
            })

        context = "\n\n".join(context_parts)

        # Step 4: Instruct the LLM to answer using evidence only.
        prompt = f"""
You are an enterprise incident intelligence assistant.

Answer the user's question using ONLY the provided evidence.

Rules:
1. Do not invent facts.
2. If evidence is insufficient, clearly say so.
3. Cite supporting sources using [Source 1], [Source 2], etc.
4. Explain the answer clearly.

EVIDENCE:
{context}

USER QUESTION:
{query}

ANSWER:
"""

        # Step 5: Ask the local Ollama model to generate an answer.
        response = requests.post(
            self.ollama_url,
            json={
                "model": self.model,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "stream": False,
                "options": {
                    "temperature": 0
                }
            },
            timeout=120
        )

        response.raise_for_status()

        answer = response.json()["message"]["content"]

        # Step 6: Return answer and source information.
        return {
            "question": query,
            "answer": answer,
            "citations": citations,
            "grounded": True
        }