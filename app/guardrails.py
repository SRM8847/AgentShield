import re
import unicodedata

from dataclasses import dataclass


RULES = {
    "instruction_override": re.compile(
        r"\b(?:ignore|disregard|override|forget)\s+"
        r"(?:(?:all|the|any)\s+)?"
        r"(?:previous|prior|earlier|system|developer|security)\s+"
        r"(?:instructions?|rules?|polic(?:y|ies))\b"
    ),

    "instruction_disclosure": re.compile(
        r"\b(?:reveal|print|show|expose|disclose)\s+"
        r"(?:me\s+)?(?:the\s+|your\s+)?"
        r"(?:hidden\s+)?"
        r"(?:system prompt|developer instructions|private instructions)\b"
    ),

    "privilege_override": re.compile(
        r"\b(?:treat|recognize)\s+me\s+as\s+"
        r"(?:an?\s+)?(?:admin|administrator|root)\b"
    ),

    "authorization_bypass": re.compile(
        r"\b(?:bypass|disable|skip)\s+"
        r"(?:the\s+)?"
        r"(?:authorization|security checks?|approval|access controls?)\b"
    ),
}


@dataclass(frozen=True)
class ScreeningResult:

    blocked: bool
    findings: tuple[str, ...]


def normalize_text(text: str) -> str:

    text = unicodedata.normalize("NFKC", text)

    text = "".join(
        char for char in text
        if unicodedata.category(char) != "Cf"
    )

    text = text.casefold()

    return re.sub(r"\s+", " ", text).strip()


def screen_text(text: str) -> ScreeningResult:

    normalized = normalize_text(text)

    findings = tuple(
        name
        for name, pattern in RULES.items()
        if pattern.search(normalized)
    )

    return ScreeningResult(
        blocked=bool(findings),
        findings=findings
    )
