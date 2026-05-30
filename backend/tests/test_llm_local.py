from app.core.config import Settings
from app.schemas import SourceType
from app.services.llm import LLMService


def test_local_ticket_ignores_sample_metadata():
    service = LLMService(Settings(llm_provider="mock"))
    text = (
        "Source: Broker API error Timestamp: 2026-05-28 09:34 GST "
        "Broker order placement started timing out during the market open window. "
        "trace_id: sample-trace-7842 account [REDACTED_ACCOUNT_ID] ip [REDACTED_IP]"
    )

    ticket = service._local_ticket(text, SourceType.broker_api_error, [], [])

    assert ticket.incident_title.startswith("Broker API: Broker order placement")
    assert "Source:" not in ticket.incident_title
    assert "Timestamp:" not in ticket.issue_summary


def test_local_cleanup_returns_structured_brief():
    service = LLMService(Settings(llm_provider="mock"))
    text = (
        "uh customer says like the broker thing is stuck pending. "
        "HTTP 504 Gateway Timeout happened twice and users reported failed submissions."
    )

    cleaned = service._local_cleanup(text)

    assert cleaned.startswith("Issue:")
    assert "Impact:" in cleaned
    assert "Technical signals:" in cleaned
    assert "HTTP 504" in cleaned
    assert "broker workflow" in cleaned
