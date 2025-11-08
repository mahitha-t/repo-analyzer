from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import tempfile
import shutil
import os
import uuid
from git import Repo, GitError
from sentence_transformers import SentenceTransformer
import numpy as np
import faiss
import json

app = FastAPI(title="repo-analyzer-backend")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Frontend URL
    allow_credentials=False,  # Changed to False since we don't need credentials
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
os.makedirs(DATA_DIR, exist_ok=True)

MODEL_NAME = "all-MiniLM-L6-v2"
model = SentenceTransformer(MODEL_NAME)


class AnalyzeRequest(BaseModel):
    repo_url: str
    max_files: Optional[int] = 50


class QueryRequest(BaseModel):
    analysis_id: str
    query: str
    top_k: Optional[int] = 5


def safe_clone(repo_url: str, dest: str):
    try:
        Repo.clone_from(repo_url, dest)
    except GitError as e:
        raise


def list_code_files(root: str, exts=None, max_files=50):
    if exts is None:
        exts = {".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".cpp", ".hpp", ".c", ".h", ".rs", ".ml", ".mli", ".mll", ".mly", ".caml"}
    files = []
    print(f"Searching for files in {root} with extensions: {exts}")  # Debug log
    for dirpath, _, filenames in os.walk(root):
        for f in filenames:
            ext = os.path.splitext(f)[1].lower()
            if ext in exts:
                full_path = os.path.join(dirpath, f)
                print(f"Found code file: {full_path}")  # Debug log
                files.append(full_path)
                if len(files) >= max_files:
                    return files
    print(f"Total files found: {len(files)}")  # Debug log
    return files
    return files


@app.post("/analyze")
def analyze(req: AnalyzeRequest):
    print(f"Analyzing repo: {req.repo_url}")  # Debug log
    analysis_id = str(uuid.uuid4())
    workdir = tempfile.mkdtemp(prefix="repo_")
    dst = os.path.join(workdir, "repo")
    
    try:
        print(f"Cloning to: {dst}")  # Debug log
        safe_clone(req.repo_url, dst)
        print("Clone successful")  # Debug log
    except Exception as e:
        error_msg = f"git clone failed: {str(e)}"
        print(f"Error: {error_msg}")  # Debug log
        shutil.rmtree(workdir, ignore_errors=True)
        raise HTTPException(status_code=400, detail=error_msg)

    print("Looking for code files...")  # Debug log
    files = list_code_files(dst, max_files=req.max_files)
    if not files:
        shutil.rmtree(workdir, ignore_errors=True)
        raise HTTPException(status_code=400, detail="No code files found in repository. Looking for: .py, .js, .jsx, .ts, .tsx, .java, .go, .cpp, .hpp, .c, .h, .rs, .ml, .mli, .mll, .mly, .caml files")

    print(f"Processing {len(files)} files")  # Debug log
    file_texts = []
    metadata = []
    for fp in files:
        try:
            with open(fp, "r", encoding="utf-8", errors="ignore") as fh:
                content = fh.read()
        except Exception:
            content = ""
        file_texts.append(content[:10000])
        metadata.append({"path": os.path.relpath(fp, dst)})

    if len(file_texts) == 0:
        shutil.rmtree(workdir, ignore_errors=True)
        raise HTTPException(status_code=400, detail="no code files found in repository")

    # embed
    embeddings = model.encode(file_texts, show_progress_bar=False)
    embeddings = np.array(embeddings).astype("float32")

    dim = embeddings.shape[1]
    index = faiss.IndexFlatL2(dim)
    index.add(embeddings)

    out_dir = os.path.join(DATA_DIR, analysis_id)
    os.makedirs(out_dir, exist_ok=True)
    faiss.write_index(index, os.path.join(out_dir, "index.faiss"))
    np.save(os.path.join(out_dir, "embeddings.npy"), embeddings)
    with open(os.path.join(out_dir, "metadata.json"), "w") as fh:
        json.dump(metadata, fh)
    info = {
        "analysis_id": analysis_id,
        "repo_url": req.repo_url,
        "file_count": len(file_texts),
    }
    with open(os.path.join(out_dir, "info.json"), "w") as fh:
        json.dump(info, fh)

    shutil.rmtree(workdir, ignore_errors=True)
    return {"analysis_id": analysis_id, "file_count": len(file_texts)}


@app.get("/results/{analysis_id}")
def results(analysis_id: str):
    out_dir = os.path.join(DATA_DIR, analysis_id)
    if not os.path.exists(out_dir):
        raise HTTPException(status_code=404, detail="analysis_id not found")
    with open(os.path.join(out_dir, "info.json"), "r") as fh:
        info = json.load(fh)
    with open(os.path.join(out_dir, "metadata.json"), "r") as fh:
        metadata = json.load(fh)
    return {"info": info, "metadata_sample": metadata[:10]}


@app.post("/query")
def query(q: QueryRequest):
    out_dir = os.path.join(DATA_DIR, q.analysis_id)
    if not os.path.exists(out_dir):
        raise HTTPException(status_code=404, detail="analysis_id not found")

    # load index & metadata
    index_path = os.path.join(out_dir, "index.faiss")
    if not os.path.exists(index_path):
        raise HTTPException(status_code=500, detail="index missing")
    index = faiss.read_index(index_path)
    with open(os.path.join(out_dir, "metadata.json"), "r") as fh:
        metadata = json.load(fh)

    q_emb = model.encode([q.query]).astype("float32")
    D, I = index.search(q_emb, q.top_k)
    results = []
    for score, idx in zip(D[0], I[0]):
        if idx < 0 or idx >= len(metadata):
            continue
        results.append({"score": float(score), "path": metadata[idx].get("path")})

    return {"query": q.query, "results": results}
