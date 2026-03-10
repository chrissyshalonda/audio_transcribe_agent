from core.config import settings
from core.hf_adapters import HFTranscriptionClient, HFEmbeddingClient
from core.local_adapters import LocalTranscriptionClient
from core.ai_interfaces import TranscriptionClient, EmbeddingClient

def get_transcription_client() -> TranscriptionClient:
    if settings.AI_MODE == "LOCAL":
        return LocalTranscriptionClient()
    return HFTranscriptionClient()

def get_embedding_client() -> EmbeddingClient:
    # Currently only HF embedding is implemented, 
    # but we could add a LocalEmbeddingClient here later.
    return HFEmbeddingClient()
