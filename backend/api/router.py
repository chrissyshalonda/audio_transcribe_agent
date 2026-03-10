from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import uuid
import os
import shutil

from db.database import get_db
from db.models import TranscriptionJob
from services.pipeline import process_audio_job
from core.hf_adapters import HFEmbeddingClient, HFLLMClient
from db.qdrant_client import qdrant_store
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

UPLOAD_DIR = "/tmp/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

class SearchRequest(BaseModel):
    query: str
    job_id: Optional[str] = None
    limit: int = 5

class ChatRequest(BaseModel):
    query: str
    job_id: Optional[str] = None


class JobSummary(BaseModel):
    id: str
    filename: str
    status: str
    created_at: datetime

@router.post("/upload")
async def upload_audio(background_tasks: BackgroundTasks, file: UploadFile = File(...), db: Session = Depends(get_db)):
    job_id = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, f"{job_id}_{file.filename}")
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    logger.info(f"Received upload: filename={file.filename}, job_id={job_id}, path={file_path}")

    new_job = TranscriptionJob(id=job_id, filename=file.filename)
    db.add(new_job)
    db.commit()
    db.refresh(new_job)
    

    background_tasks.add_task(process_audio_job, job_id, file_path, db)    
    return {"job_id": job_id, "status": "pending"}

@router.get("/jobs/{job_id}")
def get_job_status(job_id: str, db: Session = Depends(get_db)):
    logger.info(f"Fetching job status for job_id={job_id}")
    job = db.query(TranscriptionJob).filter(TranscriptionJob.id == job_id).first()
    if not job:
        logger.warning(f"Job not found for job_id={job_id}")
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "id": job.id,
        "filename": job.filename,
        "status": job.status,
        "full_text": job.full_text,
        "segments": job.segments,
        "created_at": job.created_at
    }


@router.get("/jobs", response_model=List[JobSummary])
def list_jobs(status: Optional[str] = None, db: Session = Depends(get_db)):
    """
    Return a list of transcription jobs (optionally filtered by status).
    Used by the frontend to let the user pick from existing transcripts.
    """
    query = db.query(TranscriptionJob)
    if status:
        query = query.filter(TranscriptionJob.status == status)
    logger.info(f"Listing jobs with status filter={status!r}")
    jobs = query.order_by(TranscriptionJob.created_at.desc()).all()

    return [
        JobSummary(
            id=j.id,
            filename=j.filename,
            status=j.status,
            created_at=j.created_at,
        )
        for j in jobs
    ]
    
@router.post("/search")
async def semantic_search(request: SearchRequest):
    logger.info(
        "Semantic search request received",
        extra={
            "query": request.query,
            "job_id": request.job_id,
            "limit": request.limit,
        },
    )
    embedder = HFEmbeddingClient()
    try:
        # Get query embedding
        embs = await embedder.get_embeddings([request.query])
        if not embs:
            logger.warning("Embedding client returned empty list for semantic search")
            raise HTTPException(status_code=500, detail="Failed to generate embeddings for query")

        query_vector = embs[0]
        
        # Search Qdrant
        results = qdrant_store.search(query_vector, job_id=request.job_id, limit=request.limit)
        logger.info(
            "Semantic search completed",
            extra={
                "query": request.query,
                "job_id": request.job_id,
                "result_count": len(results),
            },
        )
        return {"results": results}
    except Exception as e:
        logger.exception(f"Semantic search failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/chat")
async def chat_with_transcript(request: ChatRequest):
    logger.info(
        "Chat request received",
        extra={
            "query": request.query,
            "job_id": request.job_id,
        },
    )
    embedder = HFEmbeddingClient()
    try:
        embs = await embedder.get_embeddings([request.query])
        if not embs:
            logger.warning("Embedding client returned empty list for chat")
            raise HTTPException(status_code=500, detail="Failed to generate embeddings for query")

        query_vector = embs[0]
        # If job_id is provided, we scope search to that transcript; otherwise we search across all stored chunks.
        search_results = qdrant_store.search(query_vector, job_id=request.job_id, limit=5)
        logger.info(
            "Qdrant search for chat completed",
            extra={
                "query": request.query,
                "job_id": request.job_id,
                "context_chunks": len(search_results),
            },
        )
        
        context_texts = [r["text"] for r in search_results]
        context_str = "\n".join(context_texts)
        
        # 2. Generate answer with LLM
        system_prompt = "You are a helpful assistant analyzing a video/audio transcript. Use the provided context chunks from the transcript to answer the user's question."
        prompt = f"Context:\n{context_str}\n\nQuestion: {request.query}"
        
        llm = HFLLMClient()
        answer = await llm.generate(prompt=prompt, system_prompt=system_prompt)
        logger.info(
            "Chat LLM answer generated",
            extra={
                "query": request.query,
                "job_id": request.job_id,
                "context_len": len(context_texts),
            },
        )
        
        return {"answer": answer, "context_used": context_texts}
    except Exception as e:
        logger.exception(f"Chat endpoint failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
