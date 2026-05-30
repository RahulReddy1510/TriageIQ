from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models import Citation, DuplicateMatch, GeneratedTicket, Transcript
from app.schemas import (
    CitationSchema,
    GenerateTicketRequest,
    SimilarIncidentSchema,
    TicketListResponse,
    TicketResponse,
)
from app.services.document_ingestion import DocumentIngestionService
from app.services.duplicate import DuplicateDetectionService
from app.services.llm import LLMService
from app.services.pii import PIIRedactor


class TicketService:
    def __init__(
        self,
        redactor: PIIRedactor,
        llm_service: LLMService,
        document_service: DocumentIngestionService,
        duplicate_service: DuplicateDetectionService,
    ):
        self.redactor = redactor
        self.llm_service = llm_service
        self.document_service = document_service
        self.duplicate_service = duplicate_service

    async def generate(self, db: Session, request: GenerateTicketRequest) -> TicketResponse:
        source_text = self._resolve_source_text(db, request)
        redaction = self.redactor.redact(source_text)
        cleaned_text = await self.llm_service.clean_text(redaction.redacted_text)

        retrieved = await self.document_service.retrieve(cleaned_text, limit=4)
        citations = [
            CitationSchema(
                document_id=item.document_id,
                chunk_id=item.chunk_id,
                source_name=item.source_name,
                chunk_text=item.content[:900],
                relevance_score=round(item.score, 3),
            )
            for item in retrieved
        ]
        similar_incidents = await self.duplicate_service.find_similar(cleaned_text)

        payload = await self.llm_service.generate_ticket(
            cleaned_text=cleaned_text,
            source_type=request.source_type,
            citations=citations,
            similar_incidents=similar_incidents,
        )

        ticket = GeneratedTicket(
            incident_title=payload.incident_title,
            issue_summary=payload.issue_summary,
            severity_level=payload.severity_level.value,
            affected_system=payload.affected_system,
            input_source_type=payload.input_source_type.value,
            reproduction_steps=payload.reproduction_steps,
            expected_behavior=payload.expected_behavior,
            actual_behavior=payload.actual_behavior,
            likely_root_cause=payload.likely_root_cause,
            suggested_fix=payload.suggested_fix,
            customer_facing_response=payload.customer_facing_response,
            internal_developer_notes=payload.internal_developer_notes,
            duplicate_incident_flag=payload.duplicate_incident_flag,
            confidence_score=payload.confidence_score,
            redacted_input=redaction.redacted_text,
            cleaned_text=cleaned_text,
        )
        db.add(ticket)
        db.flush()

        for citation in payload.citations:
            db.add(
                Citation(
                    ticket_id=ticket.id,
                    document_id=citation.document_id,
                    chunk_id=citation.chunk_id,
                    source_name=citation.source_name,
                    chunk_text=citation.chunk_text,
                    relevance_score=citation.relevance_score,
                )
            )

        for match in payload.similar_incidents:
            db.add(
                DuplicateMatch(
                    ticket_id=ticket.id,
                    matched_ticket_id=match.ticket_id,
                    matched_title=match.incident_title,
                    similarity_score=match.similarity_score,
                )
            )

        db.commit()
        db.refresh(ticket)
        await self.duplicate_service.index_ticket(ticket)
        return self.to_response(ticket)

    def list(
        self,
        db: Session,
        severity: str | None = None,
        affected_system: str | None = None,
        status: str | None = None,
        duplicate: bool | None = None,
    ) -> TicketListResponse:
        query = db.query(GeneratedTicket)
        if severity:
            query = query.filter(GeneratedTicket.severity_level == severity)
        if affected_system:
            query = query.filter(GeneratedTicket.affected_system.ilike(f"%{affected_system}%"))
        if status:
            query = query.filter(GeneratedTicket.status == status)
        if duplicate is not None:
            query = query.filter(GeneratedTicket.duplicate_incident_flag.is_(duplicate))

        items = query.order_by(GeneratedTicket.created_at.desc()).all()
        return TicketListResponse(items=[self.to_response(item) for item in items], total=len(items))

    def get(self, db: Session, ticket_id: UUID) -> TicketResponse:
        ticket = db.get(GeneratedTicket, ticket_id)
        if not ticket:
            raise HTTPException(status_code=404, detail="Ticket not found")
        return self.to_response(ticket)

    def delete(self, db: Session, ticket_id: UUID) -> None:
        ticket = db.get(GeneratedTicket, ticket_id)
        if not ticket:
            raise HTTPException(status_code=404, detail="Ticket not found")
        db.delete(ticket)
        db.commit()

    def search(self, db: Session, query_text: str) -> TicketListResponse:
        query = db.query(GeneratedTicket).filter(
            or_(
                GeneratedTicket.incident_title.ilike(f"%{query_text}%"),
                GeneratedTicket.issue_summary.ilike(f"%{query_text}%"),
                GeneratedTicket.affected_system.ilike(f"%{query_text}%"),
                GeneratedTicket.likely_root_cause.ilike(f"%{query_text}%"),
            )
        )
        items = query.order_by(GeneratedTicket.created_at.desc()).all()
        return TicketListResponse(items=[self.to_response(item) for item in items], total=len(items))

    def _resolve_source_text(self, db: Session, request: GenerateTicketRequest) -> str:
        if request.raw_text:
            return request.raw_text
        if request.transcript_id:
            transcript = db.get(Transcript, request.transcript_id)
            if not transcript:
                raise HTTPException(status_code=404, detail="Transcript not found")
            return transcript.original_text
        raise HTTPException(status_code=400, detail="Provide raw_text or transcript_id")

    def to_response(self, ticket: GeneratedTicket) -> TicketResponse:
        citations = [
            CitationSchema(
                document_id=citation.document_id,
                chunk_id=citation.chunk_id,
                source_name=citation.source_name,
                chunk_text=citation.chunk_text,
                relevance_score=citation.relevance_score,
            )
            for citation in ticket.citations
        ]
        similar = [
            SimilarIncidentSchema(
                ticket_id=match.matched_ticket_id,
                incident_title=match.matched_title,
                similarity_score=match.similarity_score,
            )
            for match in ticket.duplicate_matches
        ]
        return TicketResponse(
            id=ticket.id,
            incident_title=ticket.incident_title,
            issue_summary=ticket.issue_summary,
            severity_level=ticket.severity_level,
            affected_system=ticket.affected_system,
            input_source_type=ticket.input_source_type,
            reproduction_steps=ticket.reproduction_steps,
            expected_behavior=ticket.expected_behavior,
            actual_behavior=ticket.actual_behavior,
            likely_root_cause=ticket.likely_root_cause,
            suggested_fix=ticket.suggested_fix,
            customer_facing_response=ticket.customer_facing_response,
            internal_developer_notes=ticket.internal_developer_notes,
            duplicate_incident_flag=ticket.duplicate_incident_flag,
            similar_incidents=similar,
            confidence_score=ticket.confidence_score,
            citations=citations,
            status=ticket.status,
            redacted_input=ticket.redacted_input,
            cleaned_text=ticket.cleaned_text,
            created_at=ticket.created_at,
        )

