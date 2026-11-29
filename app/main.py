"""Server FastAPI untuk antarmuka web PustakaAI (lokal)."""

import json
from typing import Optional
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.agent import LAST_API_STATUS, METRICS_LOG, run_pustaka_agent
from app.config import (
    DATA_DIR,
    STATIC_DIR,
    get_gemini_model,
    get_groq_model,
    has_valid_api_key,
    has_valid_groq_key,
)
from app.rag import rag_engine

app = FastAPI(title="PustakaAI - Asisten Cerdas Perpustakaan", version="1.0.0")

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
def serve_home():
    index_path = STATIC_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="UI belum tersedia.")
    return FileResponse(str(index_path))


@app.get("/api/health")
def health_check():
    active_model = f"groq/{get_groq_model()}" if has_valid_groq_key() else get_gemini_model()
    return {
        "status": "ok",
        "model": LAST_API_STATUS.get("model") or active_model,
        "configured_model": active_model,
        "api_key_configured": has_valid_api_key(),
        "api_reachable": LAST_API_STATUS.get("reachable"),
        "api_status_detail": LAST_API_STATUS.get("detail", ""),
        "rag_chunks": len(rag_engine.chunks),
    }


@app.get("/api/catalog")
def get_catalog():
    catalog_path = DATA_DIR / "katalog_buku.json"
    with open(catalog_path, "r", encoding="utf-8") as f:
        return {"books": json.load(f)}


@app.get("/api/metrics")
def get_metrics():
    total_calls = len(METRICS_LOG)
    total_tokens = sum(m["prompt_tokens"] + m["output_tokens"] for m in METRICS_LOG)
    total_cost_idr = round(sum(m["cost_idr"] for m in METRICS_LOG), 2)
    avg_latency = (
        round(sum(m["latency_ms"] for m in METRICS_LOG) / total_calls, 1)
        if total_calls
        else 0.0
    )
    return {
        "total_calls": total_calls,
        "total_tokens": total_tokens,
        "total_cost_idr": total_cost_idr,
        "avg_latency_ms": avg_latency,
        "recent": METRICS_LOG[-10:],
    }


@app.post("/api/upload-doc")
async def upload_document(file: UploadFile = File(...)):
    filename = file.filename or "dokumen_tambahan.txt"
    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Ukuran file maksimal 5 MB.")

    if filename.lower().endswith(".pdf"):
        try:
            added = rag_engine.add_pdf_bytes(filename, content)
        except Exception:
            raise HTTPException(status_code=400, detail="File PDF tidak valid atau tidak dapat dibaca.")
    elif filename.lower().endswith((".md", ".txt")):
        added = rag_engine.add_document(filename, content.decode("utf-8", errors="ignore"))
    else:
        raise HTTPException(status_code=400, detail="Format didukung: .pdf, .md, atau .txt")

    return {
        "status": "ok",
        "filename": filename,
        "chunks_added": added,
        "total_chunks": len(rag_engine.chunks),
    }


@app.post("/api/chat")
async def chat_endpoint(
    message: str = Form(...),
    history: str = Form("[]"),
    image: Optional[UploadFile] = File(None),
):
    try:
        parsed_history = json.loads(history) if history else []
    except json.JSONDecodeError:
        parsed_history = []

    image_bytes = None
    image_mime = None
    if image is not None and image.filename:
        image_bytes = await image.read()
        image_mime = image.content_type or "image/jpeg"

    result = run_pustaka_agent(
        user_message=message,
        history=parsed_history,
        image_bytes=image_bytes,
        image_mime=image_mime,
    )
    return result
