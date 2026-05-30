import json
import logging
import re
from typing import Any

import httpx
from pydantic import ValidationError
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import Settings
from app.schemas import CitationSchema, SeverityLevel, SimilarIncidentSchema, SourceType, TicketPayload

logger = logging.getLogger(__name__)


class LLMService:
    def __init__(self, settings: Settings):
        self.settings = settings

    async def clean_text(self, text: str) -> str:
        if self.settings.llm_provider in {"openai", "anthropic", "ollama"}:
            prompt = (
                "Clean this operational incident text. Remove filler words, preserve technical "
                "details, keep timestamps, error codes, systems, and user impact. Return clean text only.\n\n"
                f"{text}"
            )
            try:
                response = await self._complete(prompt)
                if response:
                    return response.strip()
            except Exception as exc:
                logger.warning("LLM cleanup failed, using local cleanup: %s", exc)
        return self._local_cleanup(text)

    async def generate_ticket(
        self,
        cleaned_text: str,
        source_type: SourceType,
        citations: list[CitationSchema],
        similar_incidents: list[SimilarIncidentSchema],
    ) -> TicketPayload:
        if self.settings.llm_provider in {"openai", "anthropic", "ollama"}:
            prompt = self._ticket_prompt(cleaned_text, source_type, citations, similar_incidents)
            try:
                response = await self._complete(prompt)
                payload = self._extract_json(response)
                payload["input_source_type"] = source_type.value
                payload["citations"] = [citation.model_dump(mode="json") for citation in citations]
                payload["similar_incidents"] = [
                    incident.model_dump(mode="json") for incident in similar_incidents
                ]
                payload["duplicate_incident_flag"] = any(
                    incident.similarity_score >= 0.82 for incident in similar_incidents
                )
                return TicketPayload.model_validate(payload)
            except (ValidationError, ValueError, KeyError, httpx.HTTPError) as exc:
                logger.warning("LLM ticket generation failed, using local generator: %s", exc)

        return self._local_ticket(cleaned_text, source_type, citations, similar_incidents)

    def _ticket_prompt(
        self,
        cleaned_text: str,
        source_type: SourceType,
        citations: list[CitationSchema],
        similar_incidents: list[SimilarIncidentSchema],
    ) -> str:
        schema = TicketPayload.model_json_schema()
        citation_context = "\n\n".join(
            f"Source: {citation.source_name}\nText: {citation.chunk_text}"
            for citation in citations[:4]
        )
        duplicate_context = "\n".join(
            f"{item.ticket_id}: {item.incident_title} ({item.similarity_score:.2f})"
            for item in similar_incidents
        )
        return (
            "Generate a JSON incident ticket for a FinTech or SaaS operations team. "
            "Use the exact schema fields. Do not invent citations. Keep content practical and concise.\n\n"
            f"Schema:\n{json.dumps(schema)}\n\n"
            f"Input source type: {source_type.value}\n"
            f"Cleaned incident text:\n{cleaned_text}\n\n"
            f"Retrieved documentation:\n{citation_context or 'No matched documentation.'}\n\n"
            f"Similar incidents:\n{duplicate_context or 'No similar incidents.'}\n\n"
            "Return valid JSON only."
        )

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=6))
    async def _complete(self, prompt: str) -> str:
        provider = self.settings.llm_provider
        if provider == "openai":
            return await self._complete_openai(prompt)
        if provider == "anthropic":
            return await self._complete_anthropic(prompt)
        if provider == "ollama":
            return await self._complete_ollama(prompt)
        return ""

    async def _complete_openai(self, prompt: str) -> str:
        if not self.settings.openai_api_key:
            return ""
        headers = {"Authorization": f"Bearer {self.settings.openai_api_key}"}
        payload = {
            "model": self.settings.llm_model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1,
        }
        async with httpx.AsyncClient(timeout=self.settings.llm_timeout_seconds) as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions", json=payload, headers=headers
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]

    async def _complete_anthropic(self, prompt: str) -> str:
        if not self.settings.anthropic_api_key:
            return ""
        headers = {
            "x-api-key": self.settings.anthropic_api_key,
            "anthropic-version": "2023-06-01",
        }
        payload = {
            "model": self.settings.llm_model,
            "max_tokens": 1600,
            "temperature": 0.1,
            "messages": [{"role": "user", "content": prompt}],
        }
        async with httpx.AsyncClient(timeout=self.settings.llm_timeout_seconds) as client:
            response = await client.post(
                "https://api.anthropic.com/v1/messages", json=payload, headers=headers
            )
            response.raise_for_status()
            return response.json()["content"][0]["text"]

    async def _complete_ollama(self, prompt: str) -> str:
        payload = {"model": self.settings.ollama_model, "prompt": prompt, "stream": False}
        async with httpx.AsyncClient(timeout=self.settings.llm_timeout_seconds) as client:
            response = await client.post(f"{self.settings.ollama_url}/api/generate", json=payload)
            response.raise_for_status()
            return response.json().get("response", "")

    def _extract_json(self, response: str) -> dict[str, Any]:
        cleaned = response.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?", "", cleaned).strip()
            cleaned = re.sub(r"```$", "", cleaned).strip()
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start == -1 or end == -1:
            raise ValueError("No JSON object found")
        return json.loads(cleaned[start : end + 1])

    def _local_cleanup(self, text: str) -> str:
        replacements = [
            r"\b(um|uh|like|you know|basically|actually|sort of|kind of|so)\b",
            r"\s+",
        ]
        cleaned = re.sub(replacements[0], "", text, flags=re.I)
        phrase_replacements = {
            r"\bbroker thing\b": "broker workflow",
            r"\bclicked submit trade\b": "submitted a trade",
            r"\bjust stayed pending\b": "remained pending",
            r"\bit did not confirm or reject\b": "the order did not confirm or reject",
        }
        for pattern, replacement in phrase_replacements.items():
            cleaned = re.sub(pattern, replacement, cleaned, flags=re.I)
        cleaned = re.sub(replacements[1], " ", cleaned).strip()
        incident_body = self._incident_body(cleaned)
        issue = self._first_sentence(incident_body)
        impact = self._extract_impact(incident_body)
        signals = self._extract_signals(incident_body)

        lines = [f"Issue: {issue}."]
        if impact:
            lines.append(f"Impact: {impact}")
        if signals:
            lines.append(f"Technical signals: {signals}")
        lines.append("Next action: Route to engineering with the affected system logs and relevant runbook context.")
        return "\n".join(lines)

    def _local_ticket(
        self,
        cleaned_text: str,
        source_type: SourceType,
        citations: list[CitationSchema],
        similar_incidents: list[SimilarIncidentSchema],
    ) -> TicketPayload:
        incident_body = self._incident_body(cleaned_text)
        lowered = incident_body.lower()
        severity = self._infer_severity(lowered)
        affected_system = self._infer_system(lowered)
        title_seed = self._first_sentence(incident_body)
        title = f"{affected_system}: {title_seed}"[:155].strip()
        if len(title) < 5:
            title = f"{affected_system}: Operational incident requires review"

        has_duplicate = any(item.similarity_score >= 0.82 for item in similar_incidents)
        confidence = 0.78 if citations else 0.64
        if has_duplicate:
            confidence = min(0.92, confidence + 0.08)

        return TicketPayload(
            incident_title=title,
            issue_summary=incident_body[:700],
            severity_level=severity,
            affected_system=affected_system,
            input_source_type=source_type,
            reproduction_steps=self._infer_steps(incident_body),
            expected_behavior="The affected workflow should complete without timeouts, data gaps, or user-visible errors.",
            actual_behavior=incident_body[:600],
            likely_root_cause=self._infer_root_cause(lowered),
            suggested_fix=self._infer_fix(lowered),
            customer_facing_response=(
                "The incident has been logged and routed to the engineering team. "
                "The team is reviewing the affected workflow and will provide an update after validation."
            ),
            internal_developer_notes=(
                "Review attached logs, compare with recent deployment or broker API changes, "
                "and validate against known operational runbooks."
            ),
            duplicate_incident_flag=has_duplicate,
            similar_incidents=similar_incidents,
            confidence_score=confidence,
            citations=citations,
        )

    def _infer_severity(self, text: str) -> SeverityLevel:
        if any(term in text for term in ["outage", "cannot trade", "orders failing", "critical", "all users"]):
            return SeverityLevel.critical
        if any(term in text for term in ["timeout", "500", "failed", "pipeline failure", "missing prices"]):
            return SeverityLevel.high
        if any(term in text for term in ["slow", "delayed", "dashboard", "export"]):
            return SeverityLevel.medium
        return SeverityLevel.low

    def _infer_system(self, text: str) -> str:
        if "broker" in text or "order" in text:
            return "Broker API"
        if "market data" in text or "prices" in text or "pipeline" in text:
            return "Market Data Pipeline"
        if "dashboard" in text:
            return "Trading Dashboard"
        if "excel" in text or "csv" in text or "export" in text:
            return "Operations Export"
        return "SaaS Operations"

    def _infer_root_cause(self, text: str) -> str:
        if "timeout" in text:
            return "Likely upstream timeout or retry policy exhaustion in the broker integration."
        if "missing" in text or "pipeline" in text:
            return "Likely ingestion delay, schema drift, or failed batch processing step."
        if "500" in text or "exception" in text:
            return "Likely backend exception or unhandled integration response."
        return "Likely workflow degradation that requires log correlation and runbook validation."

    def _infer_fix(self, text: str) -> str:
        if "timeout" in text:
            return "Check broker latency, retry limits, circuit breaker state, and request timeout configuration."
        if "pipeline" in text or "missing" in text:
            return "Validate ingestion jobs, source file availability, schema changes, and retry failed batches."
        if "dashboard" in text:
            return "Inspect API response payloads, frontend error logs, and recent release changes."
        return "Review logs, reproduce the workflow, and compare behavior against the relevant runbook."

    def _infer_steps(self, text: str) -> list[str]:
        steps = ["Open the affected workflow in the operations environment."]
        if "broker" in text:
            steps.append("Trigger the broker API request using the same route and payload pattern.")
        if "dashboard" in text:
            steps.append("Load the trading dashboard and apply the reported filters.")
        if "export" in text or "excel" in text or "csv" in text:
            steps.append("Run the export flow and inspect the generated file.")
        steps.append("Compare the observed behavior with recent logs and known issue documents.")
        return steps

    def _extract_impact(self, text: str) -> str:
        sentences = [item.strip() for item in re.split(r"(?<=[.!?])\s+", text) if item.strip()]
        impact_terms = ["affected", "reported", "delayed", "failed", "missing", "unable", "cannot", "blank"]
        for sentence in sentences:
            if any(term in sentence.lower() for term in impact_terms):
                return sentence[:260]
        return ""

    def _extract_signals(self, text: str) -> str:
        signals: list[str] = []
        patterns = [
            r"\bHTTP\s+\d{3}\b",
            r"\b\d{3}\s+Gateway Timeout\b",
            r"\btimeout\b",
            r"\bmissing prices\b",
            r"\bschema validation failed\b",
            r"\bpipeline failure\b",
            r"\bpending status\b",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, flags=re.I)
            if match:
                value = match.group(0)
                if value.lower() not in [item.lower() for item in signals]:
                    signals.append(value)
        return ", ".join(signals[:5])

    def _incident_body(self, text: str) -> str:
        body = text
        body = re.sub(r"(?i)\bsource:\s*(broker api error|market data pipeline failure|customer complaint transcript|trading dashboard issue|csv or excel data)\b", " ", body)
        body = re.sub(r"(?i)\btimestamp:\s*\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}(?::\d{2})?\s*\w*", " ", body)
        body = re.sub(r"(?i)\bexample error:\s*", " ", body)
        body = re.sub(r"(?i)\btrace_id:\s*\S+", " ", body)
        body = re.sub(r"(?i)\baccount\s+\[REDACTED_ACCOUNT_ID\]", " ", body)
        body = re.sub(r"(?i)\bip\s+\[REDACTED_IP\]", " ", body)
        body = re.sub(r"(?i)\bcustomer name:\s*\[REDACTED_CUSTOMER_NAME\]", " ", body)
        body = re.sub(r"(?i)\bemail:\s*\[REDACTED_EMAIL\]", " ", body)
        body = re.sub(r"\s+", " ", body).strip(" -")
        return body or text.strip()

    def _first_sentence(self, text: str) -> str:
        sentence = re.split(r"[.!?\n]", text.strip())[0]
        sentence = re.sub(r"(?i)^(issue|impact|technical signals|next action):\s*", "", sentence).strip()
        return sentence[:110] or "Operational incident requires review"
