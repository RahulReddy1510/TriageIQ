import re
from dataclasses import dataclass, field


@dataclass
class RedactionResult:
    original_text: str
    redacted_text: str
    findings: dict[str, int] = field(default_factory=dict)


class PIIRedactor:
    patterns: dict[str, re.Pattern[str]] = {
        "email": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
        "api_key": re.compile(
            r"\b(?:sk|pk|api|token|secret|bearer)[-_A-Za-z0-9]{12,}\b|Bearer\s+[A-Za-z0-9._-]{16,}",
            re.I,
        ),
        "ip_address": re.compile(
            r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b"
        ),
        "account_id": re.compile(r"\b(?:acct|account|client|customer)[-_:\s]*[A-Za-z0-9]{5,}\b", re.I),
        "customer_name": re.compile(
            r"\b(customer\s*(?:name)?\s*[:=-]\s*)([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})",
            re.I,
        ),
        "phone": re.compile(r"(?<!\d)(?:\+?\d[\d\s().-]{7,}\d)(?!\d)"),
    }

    replacements: dict[str, str] = {
        "email": "[REDACTED_EMAIL]",
        "phone": "[REDACTED_PHONE]",
        "account_id": "[REDACTED_ACCOUNT_ID]",
        "api_key": "[REDACTED_TOKEN]",
        "ip_address": "[REDACTED_IP]",
        "customer_name": r"\1[REDACTED_CUSTOMER_NAME]",
    }

    def redact(self, text: str) -> RedactionResult:
        redacted = text
        findings: dict[str, int] = {}

        for label, pattern in self.patterns.items():
            matches = pattern.findall(redacted)
            findings[label] = len(matches)
            redacted = pattern.sub(self.replacements[label], redacted)

        return RedactionResult(original_text=text, redacted_text=redacted, findings=findings)
