import os
import shutil
import logging
from sqlalchemy.orm import Session
from db.models import TranscriptionJob, Speaker
from db.qdrant_client import qdrant_store
from core.factory import get_transcription_client, get_embedding_client
from core.diarization_adapter import PyannoteDiarizationClient
from core.config import settings


logger = logging.getLogger(__name__)

def assign_speaker_to_segment(seg_start, seg_end, diarization_segments):
    """Assigns the most likely speaker to a transcription segment based on overlap."""
    best_speaker = "Unknown"
    max_overlap = 0
    
    for d_seg in diarization_segments:
        # Calculate overlap
        overlap_start = max(seg_start, d_seg["start"])
        overlap_end = min(seg_end, d_seg["end"])
        overlap = max(0, overlap_end - overlap_start)
        
        if overlap > max_overlap:
            max_overlap = overlap
            best_speaker = d_seg["speaker"]
            
    return best_speaker

async def process_audio_job(job_id: str, file_path: str, db: Session):
    try:
        logger.info(f"Starting job {job_id} for file {file_path}")
        job = db.query(TranscriptionJob).filter(TranscriptionJob.id == job_id).first()
        if not job:
             return
        job.status = "processing"
        db.commit()

        # 1. Diarization
        logger.info(f"Starting diarization for job {job_id}")
        diarizer = PyannoteDiarizationClient(hf_token=settings.HF_TOKEN)
        d_result = await diarizer.diarize(file_path)
        
        # 2. Transcription
        logger.info(f"Starting transcription for job {job_id} in {settings.AI_MODE} mode")
        transcriber = get_transcription_client()
        t_result = await transcriber.transcribe(file_path)
        
        # 3. Align Transcription Segments with Diarization
        final_segments = []
        unique_speakers = set()
        
        for seg in t_result.segments:
            speaker_label = assign_speaker_to_segment(seg["start"], seg["end"], d_result.segments)
            seg["speaker"] = speaker_label
            final_segments.append(seg)
            unique_speakers.add(speaker_label)
            
        # 4. Store Speakers in DB
        for speaker_label in unique_speakers:
            speaker = Speaker(job_id=job_id, label=speaker_label, name=f"Speaker {speaker_label}")
            db.add(speaker)
        
        # 5. Embed and Store in Vector DB
        logger.info(f"Generating embeddings for job {job_id}")
        embedder = get_embedding_client()
        
        # We store segments as the atomic units in Vector DB for better search granularity
        text_chunks = [f"[{seg['speaker']}]: {seg['text']}" for seg in final_segments]
        
        batch_size = 10
        all_embeddings = []
        try:
             for i in range(0, len(text_chunks), batch_size):
                 batch = text_chunks[i:i+batch_size]
                 batch_embs = await embedder.get_embeddings(batch)
                 all_embeddings.extend(batch_embs)
             
             # Push to Qdrant
             qdrant_store.add_chunks(job_id, text_chunks, all_embeddings)
        except Exception as e:
             logger.error(f"Embedding failed: {e}")

        # 6. Finalize DB entry
        job.status = "completed"
        job.full_text = t_result.text
        job.segments = final_segments
        db.commit()
        
        # Cleanup
        if os.path.exists(file_path):
             os.remove(file_path)
             
        logger.info(f"Job {job_id} completed successfully.")
        
    except Exception as e:
        logger.error(f"Job {job_id} failed: {e}")
        job = db.query(TranscriptionJob).filter(TranscriptionJob.id == job_id).first()
        if job:
             job.status = "failed"
             db.commit()
