import torch
import logging
import asyncio
import os
import tempfile
from typing import List, Dict, Any
from pyannote.audio import Pipeline
from pydub import AudioSegment
from core.ai_interfaces import DiarizationClient, DiarizationResult
from core.config import settings

logger = logging.getLogger(__name__)

class PyannoteDiarizationClient(DiarizationClient):
    def __init__(self, hf_token: str, device: str = "cpu"):
        logger.info(f"Initializing Pyannote Diarization Pipeline on {device}")
        self.pipeline = Pipeline.from_pretrained(
            "pyannote/speaker-diarization-3.1",
            token=hf_token
        )
        # if device == "cuda" and torch.cuda.is_available():
        #     self.pipeline.to(torch.device("cuda"))
        
    async def diarize(self, audio_path: str) -> DiarizationResult:
        temp_wav = None
        try:
            loop = asyncio.get_event_loop()
            
            # Pre-process audio to 16kHz Mono WAV for Pyannote compatibility
            logger.info(f"Pre-processing {audio_path} for diarization...")
            audio = await loop.run_in_executor(None, lambda: AudioSegment.from_file(audio_path))
            audio = audio.set_frame_rate(16000).set_channels(1)
            
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                temp_wav = tmp.name
                await loop.run_in_executor(None, lambda: audio.export(temp_wav, format="wav"))
            
            def _run_diarization(path: str):
                # Diarization is synchronous
                diarization = self.pipeline(path)
                annotation = diarization.speaker_diarization
                
                segments = []
                for turn, _, speaker in annotation.itertracks(yield_label=True):
                    segments.append({
                        "start": turn.start,
                        "end": turn.end,
                        "speaker": speaker
                    })
                return segments

            segments = await loop.run_in_executor(None, _run_diarization, temp_wav)
            return DiarizationResult(segments=segments)
            
        except Exception as e:
            logger.error(f"Pyannote Diarization Error: {e}")
            raise e
        finally:
            if temp_wav and os.path.exists(temp_wav):
                try:
                    os.remove(temp_wav)
                except Exception as cleanup_err:
                    logger.warning(f"Failed to cleanup temp diarization file {temp_wav}: {cleanup_err}")
