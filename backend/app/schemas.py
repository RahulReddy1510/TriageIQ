from datetime import datetime
from enum import Enum
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class SeverityLevel(str, Enum):
    low = "Low"
    medium = "Medium"
    high = "High"
    critical = "Critical"


class SourceType(str, Enum):
    audio = "audio"
    transcript = "transcript"
    log = "log"
    broker_api_error = "broker_api_error"
    trading_issue = "trading_issue"
    market_data_pipeline = "market_data_pipeline"
    csv_excel = "csv_excel"


class CitationSchema(BaseModel):
    source_name: str
    chunk_text: str
    relevance_score: float = Field(ge=0, le=1)
    document_id: UUID | None = None
    chunk_id: UUID | None = None


class SimilarIncidentSchema(BaseModel):
    ticket_id: UUID
    incident_title: str
    similarity_score: float = Field(ge=0, le=1)


class TicketPayload(BaseModel):
    incident_title: str = Field(min_length=5, max_length=160)
    issue_summary: str = Field(min_length=20)
    severity_level: SeverityLevel
    affected_system: str = Field(min_length=2, max_length=120)
    input_source_type: SourceType
    reproduction_steps: list[str] = Field(default_factory=list)
    expected_behavior: str = Field(min_length=5)
    actual_behavior: str = Field(min_length=5)
    likely_root_cause: str = Field(min_length=5)
    suggested_fix: str = Field(min_length=5)
    customer_facing_response: str = Field(min_length=5)
    internal_developer_notes: str = Field(min_length=5)
    duplicate_incident_flag: bool = False
    similar_incidents: list[SimilarIncidentSchema] = Field(default_factory=list)
    confidence_score: float = Field(ge=0, le=1)
    citations: list[CitationSchema] = Field(default_factory=list)


class TranscriptCreate(BaseModel):
    source_type: SourceType
    text: str = Field(min_length=5)
    filename: str | None = None


class TranscriptResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source_type: str
    filename: str | None
    original_text: str
    redacted_text: str
    cleaned_text: str | None
    created_at: datetime


class GenerateTicketRequest(BaseModel):
    source_type: SourceType
    raw_text: str | None = Field(default=None, min_length=5)
    transcript_id: UUID | None = None


class TicketResponse(TicketPayload):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    status: str
    redacted_input: str
    cleaned_text: str
    created_at: datetime


class TicketListResponse(BaseModel):
    items: list[TicketResponse]
    total: int


class DocumentResponse(BaseModel):
    id: UUID
    filename: str
    content_type: str
    chunks_created: int
    created_at: datetime


class HealthResponse(BaseModel):
    status: str
    service: str
