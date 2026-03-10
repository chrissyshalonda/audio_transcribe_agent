from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional

class TranscriptionResult:
    def __init__(self, text: str, segments: List[Dict[str, Any]] = None):
        self.text = text
        self.segments = segments or [] # e.g. [{"start": 0.0, "end": 2.5, "text": "Hello", "speaker": "SPEAKER_00"}]

class TranscriptionClient(ABC):
    @abstractmethod
    async def transcribe(self, audio_path: str) -> TranscriptionResult:
        pass

class DiarizationResult:
    def __init__(self, segments: List[Dict[str, Any]]):
        # segments: [{"start": 0.0, "end": 2.5, "speaker": "SPEAKER_00"}]
        self.segments = segments

class DiarizationClient(ABC):
    @abstractmethod
    async def diarize(self, audio_path: str) -> DiarizationResult:
        pass

class LLMClient(ABC):
    @abstractmethod
    async def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        pass

class EmbeddingClient(ABC):
    @abstractmethod
    async def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        pass
