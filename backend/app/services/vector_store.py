import logging
from dataclasses import dataclass

from app.core.config import Settings
from app.services.embedding import cosine_similarity

logger = logging.getLogger(__name__)
_MEMORY_STORE: dict[str, dict[str, tuple[list[float], dict]]] = {}


@dataclass
class VectorHit:
    id: str
    score: float
    payload: dict


class VectorStore:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.client = None
        self._connect()

    def _connect(self) -> None:
        try:
            from qdrant_client import QdrantClient

            self.client = QdrantClient(url=self.settings.qdrant_url, api_key=self.settings.qdrant_api_key)
            self.client.get_collections()
        except Exception as exc:
            logger.info("Qdrant unavailable, using in-memory vector store: %s", exc)
            self.client = None

    def ensure_collection(self, collection: str, dimensions: int) -> None:
        if not self.client:
            _MEMORY_STORE.setdefault(collection, {})
            return

        from qdrant_client.http.models import Distance, VectorParams

        try:
            self.client.get_collection(collection)
        except Exception:
            self.client.create_collection(
                collection_name=collection,
                vectors_config=VectorParams(size=dimensions, distance=Distance.COSINE),
            )

    def upsert(self, collection: str, point_id: str, vector: list[float], payload: dict) -> None:
        self.ensure_collection(collection, len(vector))
        if not self.client:
            _MEMORY_STORE.setdefault(collection, {})[point_id] = (vector, payload)
            return

        from qdrant_client.http.models import PointStruct

        self.client.upsert(
            collection_name=collection,
            points=[PointStruct(id=point_id, vector=vector, payload=payload)],
        )

    def search(self, collection: str, vector: list[float], limit: int = 5) -> list[VectorHit]:
        self.ensure_collection(collection, len(vector))
        if not self.client:
            points = _MEMORY_STORE.get(collection, {})
            hits = [
                VectorHit(id=point_id, score=cosine_similarity(vector, stored), payload=payload)
                for point_id, (stored, payload) in points.items()
            ]
            return sorted(hits, key=lambda hit: hit.score, reverse=True)[:limit]

        try:
            results = self.client.search(
                collection_name=collection,
                query_vector=vector,
                limit=limit,
                with_payload=True,
            )
            return [
                VectorHit(id=str(item.id), score=float(item.score), payload=item.payload or {})
                for item in results
            ]
        except Exception as exc:
            logger.warning("Vector search failed for %s: %s", collection, exc)
            return []

