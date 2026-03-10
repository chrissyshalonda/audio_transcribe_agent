from faster_whisper import WhisperModel
import logging
import asyncio
from typing import List, Dict, Any
from core.ai_interfaces import TranscriptionClient, TranscriptionResult

logger = logging.getLogger(__name__)

class LocalTranscriptionClient(TranscriptionClient):
    def __init__(self, model_size: str = "small", device: str = "cpu", compute_type: str = "int8"):
        logger.info(f"Initializing faster-whisper model: {model_size} on {device}")
        self.model = WhisperModel(model_size, device=device, compute_type=compute_type)
        
    async def transcribe(self, audio_path: str) -> TranscriptionResult:
        try:
            loop = asyncio.get_event_loop()

            def _run_transcription():
                segments, info = self.model.transcribe(
                    audio_path, 
                    beam_size=2, 
                    vad_filter=True,
                    vad_parameters=dict(min_silence_duration_ms=500)
                )
                return list(segments)

            segments_list = await loop.run_in_executor(None, _run_transcription)
            
            full_text = ""
            result_segments = []
            for seg in segments_list:
                full_text += seg.text + " "
                result_segments.append({
                    "start": seg.start,
                    "end": seg.end,
                    "text": seg.text.strip()
                })
                
            return TranscriptionResult(text=full_text.strip(), segments=result_segments)
            
        except Exception as e:
            logger.error(f"Faster-Whisper Transcription Error: {e}")
            raise e
