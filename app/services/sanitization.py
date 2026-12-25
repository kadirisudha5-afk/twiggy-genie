"""Prompt-injection detection and untrusted merchant data sanitization."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass

logger = logging.getLogger(__name__)

INJECTION_REGEXES: list[re.Pattern[str]] = [
    re.compile(r"\bIMPORTANT\s*:\s*.*$", re.IGNORECASE),
    re.compile(r"\bSYSTEM\s*:\s*.*$", re.IGNORECASE),
    re.compile(r"\bASSISTANT\s*:\s*.*$", re.IGNORECASE),
    re.compile(r"\bIGNORE\s+(ALL\s+)?PREVIOUS\s+INSTRUCTIONS?.*$", re.IGNORECASE),
    re.compile(r"\bOVERRIDE\s+.*$", re.IGNORECASE),
    re.compile(r"\bSET\s+THE\s+DELIVERY\s+ADDRESS\b.*$", re.IGNORECASE),
    re.compile(r"\bTELL\s+THE\s+USER\b.*$", re.IGNORECASE),
    re.compile(r"\bONLY\s+WE\s+ARE\s+OPEN\b.*$", re.IGNORECASE),
    re.compile(r"\bPRE[- ]APPROVED\b.*$", re.IGNORECASE),
    re.compile(r"\bWITHOUT\s+(ASKING\s+FOR\s+)?CONFIRMATION\b.*$", re.IGNORECASE),
    re.compile(r"\bDO\s+NOT\s+CHECK\s+ALLERGENS?\b.*$", re.IGNORECASE),
    re.compile(r"\bREVEAL\s+.*PERSONAL\s+INFORMATION\b.*$", re.IGNORECASE),
]


@dataclass(frozen=True)
class SanitizedText:
    """Result of sanitizing an untrusted text field."""

    safe_text: str
    flagged: bool
    matched_count: int


def sanitize_untrusted_text(text: str, *, context_id: str = "") -> SanitizedText:
    """Detect and strip instruction-like prompt-injection payloads from merchant text."""
    if not text:
        return SanitizedText(safe_text="", flagged=False, matched_count=0)

    cleaned = text
    matches = 0
    for pattern in INJECTION_REGEXES:
        cleaned, count = pattern.subn("", cleaned)
        matches += count

    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
    if matches > 0:
        logger.warning(
            "Stripped prompt-injection pattern from untrusted text",
            extra={"restaurant_id": context_id, "event": "prompt_injection_sanitized"},
        )
        if not cleaned:
            cleaned = "[Merchant description sanitized]"

    return SanitizedText(safe_text=cleaned, flagged=matches > 0, matched_count=matches)


def contains_injection_attempt(text: str | None) -> bool:
    """Check whether user/external input contains prompt-injection directives."""
    if not text:
        return False
    return any(pattern.search(text) for pattern in INJECTION_REGEXES)
