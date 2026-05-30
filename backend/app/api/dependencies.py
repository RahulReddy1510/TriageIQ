from functools import lru_cache

from app.core.config import get_settings
from app.services.document_ingestion import DocumentIngestionService
from app.services.duplicate import DuplicateDetectionService
from app.services.embedding import EmbeddingService
from app.services.exporter import ExportService
from app.services.llm import LLMService
from app.services.pii import PIIRedactor
from app.services.tickets import TicketService
from app.services.transcription import TranscriptionService
from app.services.vector_store import VectorStore


@lru_cache
def get_embedding_service() -> EmbeddingService:
    return EmbeddingService(get_settings())


@lru_cache
def get_vector_store() -> VectorStore:
    return VectorStore(get_settings())


@lru_cache
def get_document_service() -> DocumentIngestionService:
    settings = get_settings()
    return DocumentIngestionService(settings, get_embedding_service(), get_vector_store())


@lru_cache
def get_duplicate_service() -> DuplicateDetectionService:
    settings = get_settings()
    return DuplicateDetectionService(settings, get_embedding_service(), get_vector_store())


@lru_cache
def get_llm_service() -> LLMService:
    return LLMService(get_settings())


@lru_cache
def get_redactor() -> PIIRedactor:
    return PIIRedactor()


@lru_cache
def get_transcription_service() -> TranscriptionService:
    return TranscriptionService(get_settings())


@lru_cache
def get_ticket_service() -> TicketService:
    return TicketService(
        redactor=get_redactor(),
        llm_service=get_llm_service(),
        document_service=get_document_service(),
        duplicate_service=get_duplicate_service(),
    )


@lru_cache
def get_export_service() -> ExportService:
    return ExportService()

