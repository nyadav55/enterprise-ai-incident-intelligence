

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

# Understand what we are building
Consider a real-world scenario:
An operations engineer uploads an Oracle database troubleshooting runbook containing 100 pages.
Later, another engineer asks:
"How do I resolve ORA-12154?"
Our application should not send the entire PDF to an LLM every time.

Instead, it should:
1. Extract text from the PDF.
2. Divide the text into smaller chunks.
3. Generate an embedding for each chunk.
4. Store chunks and embeddings in PostgreSQL.
5. Retrieve relevant chunks when someone asks a question.
This is the foundation of Retrieval-Augmented Generation (RAG).



