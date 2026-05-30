import io
import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import DocumentChunk, IncidentDocument
from app.services.embedding import EmbeddingService
from app.services.vector_store import VectorHit, VectorStore


@dataclass
class RetrievedChunk:
    document_id: uuid.UUID
    chunk_id: uuid.UUID
    source_name: str
    content: str
    score: float


class DocumentIngestionService:
    def __init__(
        self,
        settings: Settings,
        embedding_service: EmbeddingService,
        vector_store: VectorStore,
    ):
        self.settings = settings
        self.embedding_service = embedding_service
        self.vector_store = vector_store

    async def ingest(
        self,
        db: Session,
        filename: str,
        content_type: str,
        data: bytes,
    ) -> tuple[IncidentDocument, int]:
        raw_text = self.extract_text(filename, content_type, data)
        document = IncidentDocument(filename=filename, content_type=content_type, raw_text=raw_text)
        db.add(document)
        db.flush()

        chunks = self.chunk_text(raw_text)
        for index, chunk in enumerate(chunks):
            chunk_id = uuid.uuid4()
            vector_id = str(chunk_id)
            db_chunk = DocumentChunk(
                id=chunk_id,
                document_id=document.id,
                chunk_index=index,
                content=chunk,
                vector_id=vector_id,
                meta={"filename": filename, "chunk_index": index},
            )
            db.add(db_chunk)
            vector = await self.embedding_service.embed(chunk)
            self.vector_store.upsert(
                self.settings.document_collection,
                vector_id,
                vector,
                {
                    "document_id": str(document.id),
                    "chunk_id": str(chunk_id),
                    "source_name": filename,
                    "content": chunk,
                },
            )

        db.commit()
        db.refresh(document)
        return document, len(chunks)

    def extract_text(self, filename: str, content_type: str, data: bytes) -> str:
        lower_name = filename.lower()
        if lower_name.endswith(".pdf") or content_type == "application/pdf":
            import fitz

            with fitz.open(stream=data, filetype="pdf") as pdf:
                return "\n".join(page.get_text() for page in pdf).strip()

        if lower_name.endswith(".docx"):
            from docx import Document as DocxDocument

            doc = DocxDocument(io.BytesIO(data))
            return "\n".join(paragraph.text for paragraph in doc.paragraphs).strip()

        if lower_name.endswith(".csv"):
            import pandas as pd

            frame = pd.read_csv(io.BytesIO(data))
            return frame.to_csv(index=False)

        if lower_name.endswith((".xlsx", ".xls")):
            import pandas as pd

            sheets = pd.read_excel(io.BytesIO(data), sheet_name=None)
            return "\n\n".join(
                f"Sheet: {name}\n{frame.to_csv(index=False)}" for name, frame in sheets.items()
            )

        return data.decode("utf-8", errors="ignore").strip()

    def chunk_text(self, text: str, chunk_size: int = 900, overlap: int = 120) -> list[str]:
        normalized = "\n".join(line.strip() for line in text.splitlines() if line.strip())
        if not normalized:
            return ["Empty document placeholder."]

        chunks: list[str] = []
        start = 0
        while start < len(normalized):
            end = min(start + chunk_size, len(normalized))
            chunks.append(normalized[start:end])
            if end == len(normalized):
                break
            start = max(0, end - overlap)
        return chunks

    async def retrieve(self, query: str, limit: int = 4) -> list[RetrievedChunk]:
        vector = await self.embedding_service.embed(query)
        hits: list[VectorHit] = self.vector_store.search(
            self.settings.document_collection, vector, limit=limit
        )
        chunks: list[RetrievedChunk] = []
        for hit in hits:
            if hit.score < 0.12:
                continue
            payload = hit.payload
            try:
                chunks.append(
                    RetrievedChunk(
                        document_id=uuid.UUID(str(payload["document_id"])),
                        chunk_id=uuid.UUID(str(payload["chunk_id"])),
                        source_name=str(payload.get("source_name", "uploaded-document")),
                        content=str(payload.get("content", "")),
                        score=float(hit.score),
                    )
                )
            except (KeyError, ValueError):
                continue
        return chunks
