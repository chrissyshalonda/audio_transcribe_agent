from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams, PointStruct
from core.config import settings
import uuid
import logging

logger = logging.getLogger(__name__)

class QdrantStore:
    def __init__(self):
        try:
            self.client = QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)
            self.collection_name = "transcripts"
            self._ensure_collection()
            logger.info("QdrantClient initialized successfully.")
        except Exception as e:
            logger.error(f"Failed to initialize QdrantClient: {e}")

    def _ensure_collection(self):
        try:
            collections = self.client.get_collections().collections
            if not any(c.name == self.collection_name for c in collections):
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(size=384, distance=Distance.COSINE), # 384 for all-MiniLM-L6-v2
                )
        except Exception as e:
             logger.error(f"Error ensuring collection: {e}")

    def add_chunks(self, job_id: str, texts: list[str], embeddings: list[list[float]]):
        logger.info(
            "Adding chunks to Qdrant",
            extra={
                "job_id": job_id,
                "text_count": len(texts),
                "embedding_count": len(embeddings),
            },
        )
        points = []
        for text, vector in zip(texts, embeddings):
            points.append(
                PointStruct(
                    id=str(uuid.uuid4()),
                    vector=vector,
                    payload={"job_id": job_id, "text": text}
                )
            )
        
        if points:
            try:
                self.client.upsert(
                    collection_name=self.collection_name,
                    points=points
                )
                logger.info(
                    "Qdrant upsert completed",
                    extra={
                        "job_id": job_id,
                        "points": len(points),
                    },
                )
            except Exception as e:
                logger.error(f"Qdrant upsert failed for job_id={job_id}: {e}")

    def search(self, query_vector: list[float], job_id: str = None, limit: int = 5):
        try:
            logger.info(
                "Qdrant search invoked",
                extra={
                    "job_id": job_id,
                    "limit": limit,
                },
            )
            filter_param = None
            if job_id:
                from qdrant_client.http.models import Filter, FieldCondition, MatchValue
                filter_param = Filter(
                    must=[
                        FieldCondition(key="job_id", match=MatchValue(value=job_id))
                    ]
                )

            results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                query_filter=filter_param,
                limit=limit
            )
            parsed = [{"text": r.payload.get("text", ""), "score": r.score} for r in results]
            logger.info(
                "Qdrant search completed",
                extra={
                    "job_id": job_id,
                    "limit": limit,
                    "result_count": len(parsed),
                },
            )
            return parsed
        except Exception as e:
            logger.error(f"Qdrant Search error: {e}")
            return []

qdrant_store = QdrantStore()
