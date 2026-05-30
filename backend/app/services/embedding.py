import hashlib
import math
import re
from app.core.config import Settings


class EmbeddingService:
    def __init__(self, settings: Settings):
        self.settings = settings

    async def embed(self, text: str) -> list[float]:
        if self.settings.openai_api_key and self.settings.llm_provider == "openai":
            vector = await self._embed_openai(text)
            if vector:
                return vector
        return self._hash_embedding(text)

    async def _embed_openai(self, text: str) -> list[float] | None:
        import httpx

        payload = {"model": "text-embedding-3-small", "input": text[:8000]}
        headers = {"Authorization": f"Bearer {self.settings.openai_api_key}"}
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(
                    "https://api.openai.com/v1/embeddings",
                    json=payload,
                    headers=headers,
                )
                response.raise_for_status()
                return response.json()["data"][0]["embedding"]
        except Exception:
            return None

    def _hash_embedding(self, text: str) -> list[float]:
        dimensions = self.settings.embedding_dimensions
        vector = [0.0] * dimensions
        tokens = re.findall(r"[a-zA-Z0-9_]+", text.lower())

        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:4], "big") % dimensions
            sign = 1 if digest[4] % 2 == 0 else -1
            vector[idx] += sign

        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right:
        return 0.0
    size = min(len(left), len(right))
    dot = sum(left[i] * right[i] for i in range(size))
    left_norm = math.sqrt(sum(value * value for value in left[:size])) or 1.0
    right_norm = math.sqrt(sum(value * value for value in right[:size])) or 1.0
    return max(0.0, min(1.0, dot / (left_norm * right_norm)))

