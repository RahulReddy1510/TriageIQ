import type { SourceType, Ticket, TicketListResponse, TranscriptResponse } from "../types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, init);
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed with status ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  listTickets(params: Record<string, string> = {}) {
    const query = new URLSearchParams(params).toString();
    return request<TicketListResponse>(`/tickets${query ? `?${query}` : ""}`);
  },
  uploadTranscript(sourceType: SourceType, text: string) {
    return request<TranscriptResponse>("/transcripts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ source_type: sourceType, text })
    });
  },
  uploadOperationalFile(file: File, sourceType: SourceType) {
    const form = new FormData();
    form.append("source_type", sourceType);
    form.append("file", file);
    return request<TranscriptResponse>("/transcripts/file", { method: "POST", body: form });
  },
  uploadAudio(file: File) {
    const form = new FormData();
    form.append("file", file);
    return request<TranscriptResponse>("/audio", { method: "POST", body: form });
  },
  uploadDocument(file: File) {
    const form = new FormData();
    form.append("file", file);
    return request<{ id: string; chunks_created: number; filename: string }>("/documents", {
      method: "POST",
      body: form
    });
  },
  generateTicket(sourceType: SourceType, rawText: string, transcriptId?: string) {
    return request<Ticket>("/tickets/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        source_type: sourceType,
        raw_text: transcriptId ? undefined : rawText,
        transcript_id: transcriptId
      })
    });
  },
  exportUrl(kind: "csv" | "xlsx") {
    return `${API_BASE}/exports/tickets.${kind}`;
  }
};

