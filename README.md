# repo-analyzer (prototype)

This workspace contains a minimal prototype of an end-to-end code intelligence pipeline.

Start with the backend FastAPI service in `backend/` which can clone a repo, embed code files with sentence-transformers, index with FAISS, and answer similarity queries.

To run quickly using Docker Compose:

```bash
docker compose up --build
```

Then POST to `http://localhost:8000/analyze` with a JSON body like:

```json
{"repo_url":"https://github.com/psf/requests.git","max_files":20}
```
