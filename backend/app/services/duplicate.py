import uuid
from dataclasses import dataclass
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import GeneratedTicket
from app.schemas import SimilarIncidentSchema
from app.services.embedding import EmbeddingService
from app.services.vector_store import VectorStore


@dataclass
class DuplicateCandidate:
    ticket_id: uuid.UUID
    title: str
    score: float


class DuplicateDetectionService:
    def __init__(
        self,
        settings: Settings,
        embedding_service: EmbeddingService,
        vector_store: VectorStore,
    ):
        self.settings = settings
        self.embedding_service = embedding_service
        self.vector_store = vector_store

    async def find_similar(
        self,
        text: str,
        exclude_ticket_id: uuid.UUID | None = None,
        limit: int = 5,
    ) -> list[SimilarIncidentSchema]:
        vector = await self.embedding_service.embed(text)
        hits = self.vector_store.search(self.settings.incident_collection, vector, limit=limit)
        matches: list[SimilarIncidentSchema] = []
        for hit in hits:
            payload = hit.payload
            ticket_id_raw = payload.get("ticket_id")
            if not ticket_id_raw:
                continue
            ticket_id = uuid.UUID(str(ticket_id_raw))
            if exclude_ticket_id and ticket_id == exclude_ticket_id:
                continue
            if hit.score < 0.35:
                continue
            matches.append(
                SimilarIncidentSchema(
                    ticket_id=ticket_id,
                    incident_title=str(payload.get("incident_title", "Untitled incident")),
                    similarity_score=round(float(hit.score), 3),
                )
            )
        return matches

    async def index_ticket(self, ticket: GeneratedTicket) -> None:
        text = f"{ticket.incident_title}\n{ticket.issue_summary}\n{ticket.likely_root_cause}"
        vector = await self.embedding_service.embed(text)
        self.vector_store.upsert(
            self.settings.incident_collection,
            str(ticket.id),
            vector,
            {
                "ticket_id": str(ticket.id),
                "incident_title": ticket.incident_title,
                "severity_level": ticket.severity_level,
                "affected_system": ticket.affected_system,
            },
        )

    def rebuild_index_from_db(self, db: Session) -> int:
        tickets = db.query(GeneratedTicket).all()
        return len(tickets)

