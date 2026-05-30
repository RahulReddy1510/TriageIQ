import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.dependencies import (
    get_document_service,
    get_export_service,
    get_llm_service,
    get_redactor,
    get_ticket_service,
    get_transcription_service,
)
from app.core.config import get_settings
from app.db.session import get_db
from app.models import ProcessingLog, Transcript
from app.schemas import (
    DocumentResponse,
    GenerateTicketRequest,
    HealthResponse,
    SourceType,
    TicketListResponse,
    TicketResponse,
    TranscriptCreate,
    TranscriptResponse,
)
from app.services.document_ingestion import DocumentIngestionService
from app.services.exporter import ExportService
from app.services.llm import LLMService
from app.services.pii import PIIRedactor
from app.services.tickets import TicketService
from app.services.transcription import TranscriptionService

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", service="triageiq-api")


@router.post("/transcripts", response_model=TranscriptResponse)
async def upload_transcript(
    payload: TranscriptCreate,
    db: Session = Depends(get_db),
    redactor: PIIRedactor = Depends(get_redactor),
    llm: LLMService = Depends(get_llm_service),
) -> TranscriptResponse:
    redaction = redactor.redact(payload.text)
    cleaned = await llm.clean_text(redaction.redacted_text)
    transcript = Transcript(
        source_type=payload.source_type.value,
        filename=payload.filename,
        original_text=payload.text,
        redacted_text=redaction.redacted_text,
        cleaned_text=cleaned,
    )
    db.add(transcript)
    db.add(ProcessingLog(event="transcript_upload", status="success", details={"source": payload.source_type.value}))
    db.commit()
    db.refresh(transcript)
    return transcript


@router.post("/transcripts/file", response_model=TranscriptResponse)
async def upload_operational_file(
    source_type: SourceType = Form(default=SourceType.csv_excel),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    redactor: PIIRedactor = Depends(get_redactor),
    llm: LLMService = Depends(get_llm_service),
    document_service: DocumentIngestionService = Depends(get_document_service),
) -> TranscriptResponse:
    data = await file.read()
    text = document_service.extract_text(file.filename or "uploaded-file", file.content_type or "text/plain", data)
    redaction = redactor.redact(text)
    cleaned = await llm.clean_text(redaction.redacted_text)
    transcript = Transcript(
        source_type=source_type.value,
        filename=file.filename,
        original_text=text,
        redacted_text=redaction.redacted_text,
        cleaned_text=cleaned,
    )
    db.add(transcript)
    db.add(ProcessingLog(event="file_transcript_upload", status="success", details={"filename": file.filename}))
    db.commit()
    db.refresh(transcript)
    return transcript


@router.post("/audio", response_model=TranscriptResponse)
async def upload_audio(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    redactor: PIIRedactor = Depends(get_redactor),
    llm: LLMService = Depends(get_llm_service),
    transcription: TranscriptionService = Depends(get_transcription_service),
) -> TranscriptResponse:
    settings = get_settings()
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    suffix = Path(file.filename or "audio.wav").suffix or ".wav"
    path = upload_dir / f"{uuid.uuid4()}{suffix}"
    path.write_bytes(await file.read())

    raw_text = transcription.transcribe(path)
    redaction = redactor.redact(raw_text)
    cleaned = await llm.clean_text(redaction.redacted_text)
    transcript = Transcript(
        source_type=SourceType.audio.value,
        filename=file.filename,
        original_text=raw_text,
        redacted_text=redaction.redacted_text,
        cleaned_text=cleaned,
    )
    db.add(transcript)
    db.add(ProcessingLog(event="audio_upload", status="success", details={"filename": file.filename}))
    db.commit()
    db.refresh(transcript)
    return transcript


@router.post("/documents", response_model=DocumentResponse)
async def upload_documentation(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    document_service: DocumentIngestionService = Depends(get_document_service),
) -> DocumentResponse:
    data = await file.read()
    document, chunks_created = await document_service.ingest(
        db=db,
        filename=file.filename or "uploaded-document",
        content_type=file.content_type or "text/plain",
        data=data,
    )
    db.add(ProcessingLog(event="document_upload", status="success", details={"filename": file.filename}))
    db.commit()
    return DocumentResponse(
        id=document.id,
        filename=document.filename,
        content_type=document.content_type,
        chunks_created=chunks_created,
        created_at=document.created_at,
    )


@router.post("/tickets/generate", response_model=TicketResponse)
async def generate_ticket(
    payload: GenerateTicketRequest,
    db: Session = Depends(get_db),
    ticket_service: TicketService = Depends(get_ticket_service),
) -> TicketResponse:
    return await ticket_service.generate(db, payload)


@router.get("/tickets", response_model=TicketListResponse)
def list_tickets(
    severity: str | None = Query(default=None),
    affected_system: str | None = Query(default=None),
    status: str | None = Query(default=None),
    duplicate: bool | None = Query(default=None),
    db: Session = Depends(get_db),
    ticket_service: TicketService = Depends(get_ticket_service),
) -> TicketListResponse:
    return ticket_service.list(db, severity, affected_system, status, duplicate)


@router.get("/tickets/search", response_model=TicketListResponse)
def search_tickets(
    q: str = Query(min_length=2),
    db: Session = Depends(get_db),
    ticket_service: TicketService = Depends(get_ticket_service),
) -> TicketListResponse:
    return ticket_service.search(db, q)


@router.get("/tickets/{ticket_id}", response_model=TicketResponse)
def get_ticket(
    ticket_id: uuid.UUID,
    db: Session = Depends(get_db),
    ticket_service: TicketService = Depends(get_ticket_service),
) -> TicketResponse:
    return ticket_service.get(db, ticket_id)


@router.delete("/tickets/{ticket_id}", status_code=204)
def delete_ticket(
    ticket_id: uuid.UUID,
    db: Session = Depends(get_db),
    ticket_service: TicketService = Depends(get_ticket_service),
) -> Response:
    ticket_service.delete(db, ticket_id)
    return Response(status_code=204)


@router.get("/exports/tickets.csv")
def export_csv(
    db: Session = Depends(get_db),
    exporter: ExportService = Depends(get_export_service),
) -> Response:
    return Response(
        content=exporter.to_csv(db),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="triageiq-incidents.csv"'},
    )


@router.get("/exports/tickets.xlsx")
def export_excel(
    db: Session = Depends(get_db),
    exporter: ExportService = Depends(get_export_service),
) -> Response:
    return Response(
        content=exporter.to_excel(db),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="triageiq-incidents.xlsx"'},
    )

