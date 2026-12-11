
# EAII - Enterprise AI Incident Intelligence

## Purpose
An Agentic AI platform for enterprise incident investigation,
root-cause analysis and evidence-backed recommendations.

## Current Features
- FastAPI backend
- Health check API
- Automated API testing

## Technology
- Python
- FastAPI
- Pytest
- Git

## Inspect folder structure
 tree app /F
 
## Run Locally
python -m uvicorn app.main:app --reload

## Run Tests
python -m pytest -v
venv\Scripts\Activate.ps1

# env and active
 
PS E:\git_ny_project\enterprise-ai-incident-intelligence> python -m venv venv
PS E:\git_ny_project\enterprise-ai-incident-intelligence> venv\Scripts\Activate.ps1
OR .\.venv\Scripts\Activate.ps1 

# layered architecture:
- models/ – database table definitions
- schemas/ – request and response validation
- repositories/ – database operations
- services/ – business logic
- api/v1/ – REST endpoints
- core/ – database configuration, authentication and shared infrastructure

# Component	What it actually does
PostgreSQL	Stores and manages actual database records, tables, indexes and files.
pgAdmin4	GUI tool to view/manage PostgreSQL. It doesn't store your database data.
Docker Container	Runs PostgreSQL in an isolated environment. Think of it as the running server environment.
Docker Volume	Stores PostgreSQL's actual data files persistently on disk, outside the container's writable layer.
FastAPI	Sends queries to PostgreSQL to read/write data.
# Why is a Docker volume important?
- If the PostgreSQL container is deleted, the volume can survive.
- If you create a new compatible PostgreSQL container and attach the same volume correctly, the database data can remain.
- If you delete the volume, you can lose the database data.
pgAdmin is like a dashboard; PostgreSQL is the database engine; the Docker volume is where the engine's data is persisted.

# to know db detail- docker
(venv) PS E:\git_ny_project\enterprise-ai-incident-intelligence> docker inspect eaiirp-postgres --format "{{json .Config.Env}}"
O/p - ["POSTGRES_USER=eaiirp_user","POSTGRES_PASSWORD=eaiirp_dev_password","POSTGRES_DB=eaiirp_db","PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/usr/lib/postgresql/16/bin","GOSU_VERSION=1.19","LANG=en_US.utf8","PG_MAJOR=16","PG_VERSION=16.16-1.pgdg13+1","PGDATA=/var/lib/postgresql/data"]

# Ollama (often spelled "Olama")
it is a free, open-source platform used to download and run large language models (LLMs) locally on your own computer rather than relying on cloud-based services like ChatGPT.
• Purpose. To make running open-source AI models (such as Llama, DeepSeek, or Mistral) simple and accessible on a personal laptop or desktop.
• Privacy and security. All data and prompts stay completely on your local device
• Cost savings. Once installed, running models locally is free and avoids recurring cloud API fees.
• Offline access. You can generate text, summarize documents, or write code without an internet connection.


# Hybrid RAG Retrieval Pipeline.
It combines:
1. Semantic search — understands meaning using embeddings.
2. Keyword search — finds exact words, phrases and error codes.
3. RRF ranking — combines both result rankings.
4. Deduplication — removes repeated chunks.
5. Relevance threshold — filters weak matches.
6. Source tracking — returns document title, filename and page number.
Target architecture:
User Query → Semantic + Keyword Search → RRF → Reranking → Relevant Chunks → RAG Answer with Citations

# important real-world problem: semantic search and keyword search returned different rankings for the same query - "First respect other time"
Our hybrid implementation has two possible causes to investigate:
1. Semantic threshold: search() filters results using distance <= 0.40. If demotxt2.txt scores below that threshold, semantic search excludes it.
2. Keyword search: PostgreSQL full-text search may tokenize apostrophes and words differently. We need to inspect its actual results.
Lesson: Uploading a document and processing a document are two separate stages in our RAG ingestion pipeline.
# 1. Results comparison
Document	Semantic similarity	Keyword score
demotxt2.txt	1.0000	0.2669
demotxt.txt	0.7923	0.5508

# 2. Why did hybrid rank them equally? Both documents ranked first and second across the two retrieval methods, but in opposite orders.
RRF calculation:
\[
RRF = \frac{1}{61}+\frac{1}{62}
\]

Both receive the same score:
0.03252247

1. What real-world question can this create?
Imagine a production incident at an enterprise:
Production scenario

An application is experiencing repeated database connection timeouts. The support engineer searches:

"How do I resolve intermittent database connection failures after deployment?"

The knowledge base contains:
- A runbook with the exact phrase "database connection timeout".
- A historical incident describing "connection pool exhaustion after deployment".
- A troubleshooting document discussing "intermittent service connectivity".
Semantic search may rank the historical incident higher because its meaning is similar. Keyword search may rank the runbook higher because it contains exact technical terms.

Problem: Which document should the AI agent use to investigate the incident?
This is a realistic retrieval problem: different retrieval methods can identify different useful evidence.

2. Architect-level interview question
"How would you design an enterprise RAG retrieval architecture when semantic and keyword search return conflicting results, and how would you ensure the AI agent uses the most relevant evidence?"

3. Architect-level answer
You can explain it like this in an interview:

"I would use a multi-stage retrieval architecture rather than depending on a single search technique.

First, I would generate an embedding for the user's query and perform semantic search using pgvector. This helps identify documents with similar meaning, even when exact keywords differ.

In parallel, I would perform keyword search using PostgreSQL full-text search. This is important for exact technical terms such as error codes, service names and database exceptions.

Next, I would combine both result sets using Reciprocal Rank Fusion (RRF). RRF merges the rankings without requiring the semantic and keyword scores to be directly comparable.

After that, I would apply a reranking model to evaluate the relevance of each query-document pair and reorder the candidate chunks.

Finally, I would pass only the most relevant chunks, with their source information, to the RAG generation layer. The LLM generates an answer grounded in those sources, with citations. If evidence is insufficient, it should report that rather than inventing a root cause."

<!-- An architect does not simply say, "I implemented vector search." The stronger answer is: 
"I designed a multi-stage retrieval pipeline that balances semantic relevance, exact keyword matching, ranking quality, evidence traceability, latency and security." -->

# Our pipeline becomes:
# User Query → Semantic + Keyword Search → RRF → Reranker → Top Relevant Chunks
Semantic search- Finds conceptually similar document chunks using embeddings.
Keyword search - Finds matching terms using PostgreSQL full-text search.
Reciprocal Rank Fusion (RRF) - Combines both retrieval rankings.
CrossEncoder reranking - Scores query-document relevance and reorders candidates.
Top-K results - Returns the final most relevant chunks.

# Interview concept to remember
RAG does not train the LLM on your documents. It retrieves relevant information at query time and supplies that information as context so the model can generate an evidence-supported response.

RAGService handles retrieval, prompt preparation and citations.
OllamaProvider handles communication with the LLM.

# Step 1 – Check Ollama independently
Keep your FastAPI server running. Open another PowerShell terminal and run:
ollama list
ollama run qwen2.5:3b
Ask: any question

# EAIIRP API has successfully completed the end-to-end investigation flow
1. Incident retrieval: The service fetched the incident from PostgreSQL using its UUID.
2. LangGraph execution: The investigation workflow executed successfully.
3. RAG retrieval: It retrieved supporting evidence from db_runbook.
4. LLM analysis: Ollama generated a structured root-cause assessment.
5. Pydantic validation: The response matches your InvestigationResult schema.
6. API integration: FastAPI returned the investigation as JSON.