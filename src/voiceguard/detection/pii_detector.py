
import re
from dataclasses import dataclass

from voiceguard.models import Speaker


@dataclass(frozen=True)
class PIIMatch:
    """Represents a detected piece of personally identifiable information."""

    category: str
    evidence: str
    start: int
    end: int
    speaker: Speaker


# Patterns for common sensitive information.
PII_PATTERNS = {
    "EMAIL": re.compile(
        r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
        re.IGNORECASE,
    ),
    "PHONE": re.compile(
        r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)"
    ),
    "PAN": re.compile(
        r"\b[A-Z]{5}\d{4}[A-Z]\b",
        re.IGNORECASE,
    ),
    "AADHAAR_LIKE": re.compile(
        r"(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)"
    ),
}


def detect_pii(text: str, speaker: Speaker) -> list[PIIMatch]:
    """
    Detect PII in a transcript segment.

    Returns matches with their category, evidence, character positions,
    and speaker identity.
    """

    if not isinstance(text, str):
        raise TypeError("text must be a string")

    if not isinstance(speaker, Speaker):
        raise TypeError("speaker must be a Speaker enum value")

    matches = []

    for category, pattern in PII_PATTERNS.items():
        for match in pattern.finditer(text):
            matches.append(
                PIIMatch(
                    category=category,
                    evidence=match.group(),
                    start=match.start(),
                    end=match.end(),
                    speaker=speaker,
                )
            )

    return sorted(matches, key=lambda item: item.start)

