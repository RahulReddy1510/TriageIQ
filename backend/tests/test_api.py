from io import BytesIO

from openpyxl import load_workbook


def test_health_check(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_transcript_upload(client):
    response = client.post(
        "/api/transcripts",
        json={
            "source_type": "broker_api_error",
            "text": "Broker API returned timeout for account ACCT-908172 while placing an order.",
            "filename": "broker-timeout.txt",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["source_type"] == "broker_api_error"
    assert "[REDACTED_ACCOUNT_ID]" in body["redacted_text"]


def test_ticket_generation_schema(client):
    response = client.post(
        "/api/tickets/generate",
        json={
            "source_type": "market_data_pipeline",
            "raw_text": "Market data pipeline failure caused missing prices for AED pairs after the 09:30 batch.",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["severity_level"] in ["Low", "Medium", "High", "Critical"]
    assert body["affected_system"] == "Market Data Pipeline"
    assert "suggested_fix" in body
    assert isinstance(body["reproduction_steps"], list)


def test_document_ingestion_and_rag_citations(client):
    doc = (
        "Broker API Runbook\n"
        "Timeout errors should be checked against broker latency, retry limits, and circuit breaker state."
    ).encode("utf-8")
    upload = client.post(
        "/api/documents",
        files={"file": ("broker-runbook.md", doc, "text/markdown")},
    )
    assert upload.status_code == 200
    assert upload.json()["chunks_created"] >= 1

    ticket = client.post(
        "/api/tickets/generate",
        json={
            "source_type": "broker_api_error",
            "raw_text": "Broker API timeout while placing trade orders for several users.",
        },
    )

    assert ticket.status_code == 200
    assert ticket.json()["citations"]


def test_duplicate_detection(client):
    payload = {
        "source_type": "broker_api_error",
        "raw_text": "Broker API timeout prevents order placement during peak trading window.",
    }
    first = client.post("/api/tickets/generate", json=payload)
    assert first.status_code == 200

    second = client.post(
        "/api/tickets/generate",
        json={
            "source_type": "broker_api_error",
            "raw_text": "Order placement fails because the broker API timeout occurs in the peak trading window.",
        },
    )

    assert second.status_code == 200
    assert second.json()["similar_incidents"]


def test_excel_export(client):
    client.post(
        "/api/tickets/generate",
        json={
            "source_type": "trading_issue",
            "raw_text": "Trading dashboard is slow when loading positions after market open.",
        },
    )

    response = client.get("/api/exports/tickets.xlsx")

    assert response.status_code == 200
    workbook = load_workbook(BytesIO(response.content))
    sheet = workbook["Incident Report"]
    assert sheet["A1"].value == "Ticket ID"
    assert sheet.max_row >= 2


def test_csv_export(client):
    client.post(
        "/api/tickets/generate",
        json={
            "source_type": "csv_excel",
            "raw_text": "Excel export is missing settlement rows for yesterday batch.",
        },
    )

    response = client.get("/api/exports/tickets.csv")

    assert response.status_code == 200
    assert "Incident Title" in response.text

