import os
import math
from pydub import AudioSegment
import logging

logger = logging.getLogger(__name__)

class AudioHandler:
    def __init__(self, chunk_length_ms: int = 5 * 60 * 1000, overlap_ms: int = 2000):
        self.chunk_length_ms = chunk_length_ms
        self.overlap_ms = overlap_ms

    def chunk_audio(self, file_path: str, output_dir: str) -> list[str]:
        try:
            audio = AudioSegment.from_file(file_path)
            file_name = os.path.splitext(os.path.basename(file_path))[0]
            chunks = []

            save_path = os.path.join(output_dir, file_name)
            os.makedirs(save_path, exist_ok=True)
            
            duration_ms = len(audio)
            step = self.chunk_length_ms - self.overlap_ms
            
            start_time = 0
            idx = 0
            while start_time < duration_ms:
                end_time = start_time + self.chunk_length_ms
                chunk = audio[start_time:end_time]
                
                chunk_path = os.path.join(save_path, f"{file_name}_{idx:03d}.mp3")

                chunk.export(chunk_path, format="mp3", bitrate="192k")
                chunks.append(chunk_path)
                
                start_time += step
                idx += 1
                
            logger.info(f"Done! {file_name} split into {len(chunks)} chunks.")
            return chunks
        except Exception as e:
            logger.error(f"Error chunking audio: {e}")
            raise e