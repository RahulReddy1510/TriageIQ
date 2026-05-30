from app.services.pii import PIIRedactor


def test_pii_redaction_patterns():
    text = (
        "Customer name: Sample User, email user@example.test, phone +971 55 123 4567, "
        "account ACCT-778899, token sk_test_1234567890abcdef, IP 10.0.1.25."
    )

    result = PIIRedactor().redact(text)

    assert "[REDACTED_CUSTOMER_NAME]" in result.redacted_text
    assert "[REDACTED_EMAIL]" in result.redacted_text
    assert "[REDACTED_PHONE]" in result.redacted_text
    assert "[REDACTED_ACCOUNT_ID]" in result.redacted_text
    assert "[REDACTED_TOKEN]" in result.redacted_text
    assert "[REDACTED_IP]" in result.redacted_text

