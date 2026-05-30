export type SourceType =
  | "audio"
  | "transcript"
  | "log"
  | "broker_api_error"
  | "trading_issue"
  | "market_data_pipeline"
  | "csv_excel";

export type SeverityLevel = "Low" | "Medium" | "High" | "Critical";

export interface Citation {
  source_name: string;
  chunk_text: string;
  relevance_score: number;
  document_id?: string;
  chunk_id?: string;
}

export interface SimilarIncident {
  ticket_id: string;
  incident_title: string;
  similarity_score: number;
}

export interface Ticket {
  id: string;
  incident_title: string;
  issue_summary: string;
  severity_level: SeverityLevel;
  affected_system: string;
  input_source_type: SourceType;
  reproduction_steps: string[];
  expected_behavior: string;
  actual_behavior: string;
  likely_root_cause: string;
  suggested_fix: string;
  customer_facing_response: string;
  internal_developer_notes: string;
  duplicate_incident_flag: boolean;
  similar_incidents: SimilarIncident[];
  confidence_score: number;
  citations: Citation[];
  status: string;
  redacted_input: string;
  cleaned_text: string;
  created_at: string;
}

export interface TicketListResponse {
  items: Ticket[];
  total: number;
}

export interface TranscriptResponse {
  id: string;
  source_type: SourceType;
  filename?: string;
  original_text: string;
  redacted_text: string;
  cleaned_text?: string;
  created_at: string;
}

