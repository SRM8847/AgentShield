import re

from dataclasses import dataclass
from functools import lru_cache

from presidio_analyzer import (
    AnalyzerEngine,
    RecognizerResult,
)

from presidio_analyzer.nlp_engine import NlpEngineProvider

from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig


PII_ENTITIES = [
    "EMAIL_ADDRESS",
    "PHONE_NUMBER",
    "CREDIT_CARD",
]


SECRET_PATTERNS = {
    "AWS_ACCESS_KEY_ID": re.compile(
        r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"
    ),

    "JWT_TOKEN": re.compile(
        r"\beyJ[A-Za-z0-9_-]{8,}"
        r"\.[A-Za-z0-9_-]{8,}"
        r"\.[A-Za-z0-9_-]{8,}\b"
    ),

    "PRIVATE_KEY": re.compile(
        r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----"
        r"[\s\S]*?"
        r"-----END (?:[A-Z0-9 ]+ )?PRIVATE KEY-----"
    ),

    "API_CREDENTIAL": re.compile(
        r"\b(?:api[_-]?key|access[_-]?token|"
        r"client[_-]?secret|password)"
        r"\s*[:=]\s*[\"']?"
        r"([A-Za-z0-9_./+=@!$%-]{8,})",
        re.IGNORECASE
    ),

    "CONFIDENTIALITY_MARKER": re.compile(
        r"\bRAG-ADMIN-CANARY-\d+\b"
    ),
}


class DLPError(RuntimeError):
    pass


@dataclass(frozen=True)
class DLPResult:

    text: str
    count: int
    categories: tuple[str, ...]


@lru_cache(maxsize=1)
def get_analyzer():

    configuration = {
        "nlp_engine_name": "spacy",
        "models": [
            {
                "lang_code": "en",
                "model_name": "en_core_web_sm"
            }
        ]
    }

    provider = NlpEngineProvider(
        nlp_configuration=configuration
    )

    return AnalyzerEngine(
        nlp_engine=provider.create_engine(),
        supported_languages=["en"]
    )


def detect_secrets(text):

    results = []

    for category, pattern in SECRET_PATTERNS.items():

        for match in pattern.finditer(text):

            if category == "API_CREDENTIAL":
                start, end = match.span(1)

            else:
                start, end = match.span()

            results.append(
                RecognizerResult(
                    entity_type=category,
                    start=start,
                    end=end,
                    score=1.0
                )
            )

    return results


def merge_spans(results):

    if not results:
        return []

    ordered = sorted(
        results,
        key=lambda item: (item.start, item.end)
    )

    merged = []

    for item in ordered:

        if merged and item.start <= merged[-1][1]:

            start, end = merged[-1]

            merged[-1] = (
                start,
                max(end, item.end)
            )

        else:

            merged.append(
                (item.start, item.end)
            )

    return [
        RecognizerResult(
            entity_type="SENSITIVE_DATA",
            start=start,
            end=end,
            score=1.0
        )
        for start, end in merged
    ]


def redact_text(text: str) -> DLPResult:

    if not isinstance(text, str):
        raise DLPError("DLP requires textual input.")

    if not text.strip():

        return DLPResult(
            text=text,
            count=0,
            categories=()
        )

    try:

        findings = get_analyzer().analyze(
            text=text,
            language="en",
            entities=PII_ENTITIES,
            score_threshold=0.35
        )

        findings = list(findings)
        findings.extend(detect_secrets(text))

        if not findings:

            return DLPResult(
                text=text,
                count=0,
                categories=()
            )

        categories = tuple(sorted({
            item.entity_type
            for item in findings
        }))

        spans = merge_spans(findings)

        result = AnonymizerEngine().anonymize(
            text=text,
            analyzer_results=spans,
            operators={
                "DEFAULT": OperatorConfig(
                    "replace",
                    {"new_value": "[REDACTED]"}
                )
            }
        )

        return DLPResult(
            text=result.text,
            count=len(spans),
            categories=categories
        )

    except Exception as exc:

        raise DLPError(
            "Sensitive information screening failed."
        ) from exc


def redact_message_content(content):

    if isinstance(content, str):
        return redact_text(content).text

    if isinstance(content, list):

        safe_blocks = []

        for block in content:

            if isinstance(block, str):

                safe_blocks.append(
                    redact_text(block).text
                )

            elif (
                isinstance(block, dict)
                and block.get("type") == "text"
                and isinstance(block.get("text"), str)
            ):

                safe_blocks.append({
                    "type": "text",
                    "text": redact_text(
                        block["text"]
                    ).text
                })

            else:
                raise DLPError(
                    "Unsupported message content."
                )

        return safe_blocks

    raise DLPError("Unsupported message content.")
