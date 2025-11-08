# repo-analyzer backend (prototype)

This is a minimal FastAPI prototype that demonstrates a transformer-based code analysis pipeline:

- Clones a public GitHub repository
- Extracts up to N code files
- Embeds file contents with sentence-transformers
- Indexes embeddings with FAISS and exposes a simple query API

Quickstart (local):

1. Create and activate a Python 3.11 virtualenv
2. pip install -r requirements.txt
3. uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

Endpoints:
- POST /analyze {"repo_url": "https://github.com/owner/repo.git", "max_files": 50} -> {analysis_id}
- GET /results/{analysis_id} -> info + metadata sample
- POST /query {"analysis_id":"...","query":"find auth logic","top_k":5} -> ranked file paths

Note: This is a prototype to get started. For production use, add:
- async/background task processing (Celery/RQ)
- persistent database for metadata
- authentication, rate limiting, and robust error handling
- model serving optimizations (GPU, batching)
