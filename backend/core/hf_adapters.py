import logging
from typing import List, Optional
from huggingface_hub import AsyncInferenceClient
from core.config import settings
from core.ai_interfaces import (
    TranscriptionClient,
    LLMClient,
    EmbeddingClient,
    TranscriptionResult
)

logger = logging.getLogger(__name__)

HF_INFERENCE_URL = "https://router.huggingface.co/hf-inference"
HF_V1_URL = "https://router.huggingface.co/v1"

class HFTranscriptionClient(TranscriptionClient):
    def __init__(self):
        if not settings.HF_TOKEN:
             raise ValueError("HF_TOKEN is not set in environment variables.")
        self.client = AsyncInferenceClient(token=settings.HF_TOKEN, base_url=HF_INFERENCE_URL)
        self.model = "distil-whisper/distil-large-v3"
        
    async def transcribe(self, audio_path: str) -> TranscriptionResult:
        try:
            with open(audio_path, "rb") as f:
                audio_data = f.read()

            response = await self.client.automatic_speech_recognition(
                audio_data,
                model=self.model
            )
            
            text = ""
            if isinstance(response, dict):
                text = response.get("text", "")
            elif isinstance(response, str):
                text = response
                
            if not text:
                logger.warning(f"Empty transcription result for {audio_path}")
                
            return TranscriptionResult(text=text, segments=[])
                
        except Exception as e:
            logger.error(f"HF Transcription Error: {e}")
            raise e

class HFLLMClient(LLMClient):
    def __init__(self):
        if not settings.HF_TOKEN:
             raise ValueError("HF_TOKEN is not set in environment variables.")

        self.client = AsyncInferenceClient(token=settings.HF_TOKEN, base_url=HF_V1_URL)
        self.model = "meta-llama/Meta-Llama-3-8B-Instruct"

    async def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        messages = []
        if system_prompt:
             messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
             response = await self.client.chat_completion(
                 model=self.model,
                 messages=messages,
                 max_tokens=500
             )
             
             if response.choices and len(response.choices) > 0:
                 return response.choices[0].message.content.strip()
             return str(response)
        except Exception as e:
            logger.error(f"HF LLM Error: {e}")
            raise e

class HFEmbeddingClient(EmbeddingClient):
    def __init__(self):
        if not settings.HF_TOKEN:
             raise ValueError("HF_TOKEN is not set in environment variables.")

        self.client = AsyncInferenceClient(token=settings.HF_TOKEN, base_url=HF_INFERENCE_URL)
        self.model = "sentence-transformers/all-MiniLM-L6-v2"

    async def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        try:
            logger.info(
                "HFEmbeddingClient.get_embeddings called",
                extra={
                    "text_count": len(texts),
                    "sample_text": texts[0][:200] if texts else "",
                },
            )
            response = await self.client.feature_extraction(
                text=texts,
                model=self.model
            )

            if hasattr(response, "tolist"):
                vectors = response.tolist()
            else:
                vectors = response

            logger.info(
                "HFEmbeddingClient.get_embeddings completed",
                extra={
                    "text_count": len(texts),
                    "vector_count": len(vectors) if vectors is not None else 0,
                },
            )
            return vectors
        except Exception as e:
            logger.error(f"HF Embedding Error: {e}")
            raise e
