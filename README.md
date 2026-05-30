# TriageIQ - AI Incident Triage Copilot for FinTech and SaaS Operations

TriageIQ converts messy operational inputs into structured engineering-ready incident tickets and Excel-ready reports. It supports voice notes, support transcripts, broker API errors, trading issue reports, system logs, market data pipeline failures, and CSV or Excel operational data.

## Problem Statement

FinTech and SaaS operations teams receive incident details through calls, chat notes, logs, spreadsheets, and internal documents. The information is often unclear, duplicated, incomplete, or mixed with sensitive data. Engineers need a clean issue summary, severity, likely root cause, reproduction steps, suggested fix, and relevant runbook references before they can act.

TriageIQ automates that first triage layer while keeping the final output structured, traceable, and exportable.

## Key Features

- Audio upload and transcription with Whisper or faster-whisper
- Transcript, log, CSV, and Excel upload
- LLM cleanup for messy operational text
- Product documentation ingestion for PDF, DOCX, Markdown, text, CSV, and Excel files
- RAG retrieval with embeddings, vector storage, and citation tracking
- Structured incident ticket generation with Pydantic validation
- Duplicate incident detection using vector similarity
- PII redaction for emails, phone numbers, account IDs, customer names, tokens, and IP addresses
- PostgreSQL storage for transcripts, documents, chunks, tickets, citations, duplicate matches, and processing logs
- Excel and CSV exports for incident reports
- React dashboard with filters for severity, affected system, status, and duplicate state
- Docker Compose setup with PostgreSQL, Qdrant, FastAPI, and React
- Optional local LLM runtime through Ollama

## Tech Stack

| Layer | Technology |
| --- | --- |
| Frontend | React, TypeScript, Tailwind CSS, Vite |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy |
| Database | PostgreSQL |
| Vector database | Qdrant |
| LLM providers | OpenAI, Anthropic Claude, Ollama, local deterministic fallback |
| Speech-to-text | faster-whisper |
| File processing | pandas, openpyxl, PyMuPDF, python-docx |
| Testing | pytest, Vitest, React Testing Library |
| Deployment | Docker, Docker Compose |

## Architecture Overview

```mermaid
flowchart LR
    A["React dashboard"] --> B["FastAPI backend"]
    B --> C["PostgreSQL"]
    B --> D["Whisper transcription"]
    B --> E["LLM service"]
    B --> F["PII redaction"]
    B --> G["Document ingestion"]
    G --> H["Embedding service"]
    H --> I["Qdrant vector store"]
    I --> E
    E --> J["Structured ticket"]
    J --> C
    C --> K["Excel and CSV export"]
```

## System Workflow

1. A user uploads audio, pastes a transcript, uploads logs, or submits CSV/Excel operational data.
2. Audio is transcribed into text.
3. Sensitive values are redacted before display.
4. The LLM cleans the text while preserving technical meaning.
5. Uploaded documentation is parsed, chunked, embedded, and stored in Qdrant.
6. The cleaned incident text retrieves relevant documentation chunks.
7. The LLM generates a structured incident ticket with citations.
8. Pydantic validates the output schema.
9. Duplicate detection compares the new incident against past tickets.
10. PostgreSQL stores the full incident workflow.
11. The dashboard displays the ticket and supports Excel or CSV export.

## Folder Structure

```text
triageiq/
  backend/
    app/
      api/
      core/
      db/
      services/
      main.py
      models.py
      schemas.py
    tests/
    Dockerfile
    requirements.txt
    pytest.ini
  frontend/
    src/
      api/
      test/
      App.tsx
      App.test.tsx
      main.tsx
      styles.css
      types.ts
    Dockerfile
    package.json
    vite.config.ts
    tailwind.config.js
  sample_data/
    docs/
    broker_api_timeout.txt
    market_data_pipeline_failure.log
    customer_complaint_transcript.txt
    trading_dashboard_issue.txt
    excel_upload_issue.csv
  docker-compose.yml
  .env.example
  README.md
```

## Backend Setup

```bash
cd triageiq/backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

For PowerShell:

```powershell
cd triageiq\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create a root `.env` file from the template:

```powershell
cd .. 
Copy-Item .env.example .env
```

Run the backend:

```bash
export DATABASE_URL=sqlite+pysqlite:///./triageiq-dev.db
export QDRANT_URL=memory://local
export LLM_PROVIDER=mock
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

For PowerShell:

```powershell
$env:DATABASE_URL="sqlite+pysqlite:///./triageiq-dev.db"
$env:QDRANT_URL="memory://local"
$env:LLM_PROVIDER="mock"
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Frontend Setup

```bash
cd triageiq/frontend
npm install
npm run dev
```

The dashboard runs at:

```text
http://localhost:5173
```

## Docker Setup

From the project root:

```bash
cp .env.example .env
docker compose up --build
```

For PowerShell:

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Services:

- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000`
- API docs: `http://localhost:8000/docs`
- Qdrant: `http://localhost:6333`
- PostgreSQL: `localhost:5432`

To enable the optional Ollama service:

```bash
docker compose --profile local-llm up --build
```

Set `LLM_PROVIDER=ollama` in `.env` when using Ollama.

## Environment Variables

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | SQLAlchemy connection URL |
| `QDRANT_URL` | Qdrant service URL |
| `LLM_PROVIDER` | `mock`, `openai`, `anthropic`, or `ollama` |
| `LLM_MODEL` | Cloud model name |
| `OPENAI_API_KEY` | OpenAI key when using OpenAI |
| `ANTHROPIC_API_KEY` | Anthropic key when using Claude |
| `OLLAMA_URL` | Ollama runtime URL |
| `OLLAMA_MODEL` | Ollama model name |
| `WHISPER_MODEL` | faster-whisper model size |
| `WHISPER_DEVICE` | `cpu` or `cuda` |
| `UPLOAD_DIR` | Backend upload directory |

## API Endpoint Documentation

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Health check |
| `POST` | `/api/audio` | Upload audio and create a transcript |
| `POST` | `/api/transcripts` | Upload transcript, log, or error text |
| `POST` | `/api/transcripts/file` | Upload CSV or Excel operational data |
| `POST` | `/api/documents` | Upload internal documentation |
| `POST` | `/api/tickets/generate` | Generate a structured ticket |
| `GET` | `/api/tickets` | List tickets with filters |
| `GET` | `/api/tickets/{ticket_id}` | Get ticket details |
| `DELETE` | `/api/tickets/{ticket_id}` | Delete a ticket |
| `GET` | `/api/tickets/search?q=value` | Search tickets |
| `GET` | `/api/exports/tickets.xlsx` | Export Excel report |
| `GET` | `/api/exports/tickets.csv` | Export CSV report |

## Database Schema Overview

| Table | Purpose |
| --- | --- |
| `transcripts` | Original, redacted, and cleaned input text |
| `documents` | Uploaded documentation |
| `document_chunks` | Parsed chunks connected to vector IDs |
| `generated_tickets` | Structured incident tickets |
| `citations` | Retrieved document chunks used by tickets |
| `duplicate_matches` | Similar ticket matches with scores |
| `processing_logs` | Upload and workflow status events |

## Sample Input and Output

Input:

```text
Broker API timeout prevents order placement during market open. Several users report failed trade submissions.
```

Output:

```json
{
  "incident_title": "Broker API: Broker API timeout prevents order placement during market open",
  "severity_level": "High",
  "affected_system": "Broker API",
  "likely_root_cause": "Likely upstream timeout or retry policy exhaustion in the broker integration.",
  "suggested_fix": "Check broker latency, retry limits, circuit breaker state, and request timeout configuration.",
  "duplicate_incident_flag": false,
  "confidence_score": 0.78
}
```

## Testing Instructions

Backend:

```bash
cd triageiq/backend
pytest
```

Frontend:

```bash
cd triageiq/frontend
npm test
```

## Export Report Explanation

The Excel report includes:

- Ticket ID
- Incident title
- Severity
- Affected system
- Duplicate status
- Confidence score
- Root cause
- Suggested fix
- Created timestamp

The workbook uses bold headers, frozen header row, and adjusted column widths for readability.

## Screenshots

Add dashboard screenshots after running the app locally:

- Main dashboard
- Ticket detail view
- Documentation upload flow
- Excel export preview

## Future Improvements

- OCR for dashboard screenshots and uploaded images
- Slack, Jira, GitHub Issues, and Linear integrations
- Arabic and Hindi support for multilingual operations teams
- Streaming transcription and live ticket drafting
- Role-based routing for backend, frontend, data, and infrastructure teams
- RAG quality scoring with curated incident datasets
- Authentication and workspace-level access controls
- Cloud deployment templates for AWS, Azure, and GCP
