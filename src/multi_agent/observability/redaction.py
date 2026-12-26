"""Redact credentials and sensitive payloads before they reach a log."""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from typing import Any

_REDACTED = "[REDACTED]"
_SENSITIVE_FIELD = re.compile(
    r"(api[_-]?key|access[_-]?token|auth(?:orization)?|password|secret|credential)",
    re.IGNORECASE,
)
_ASSIGNED_CREDENTIAL = re.compile(
    r"(?i)\b(authorization|api[_-]?key|access[_-]?token|password|secret)"
    r"(\s*[:=]\s*)(?:bearer\s+)?(?:\"[^\"]*\"|'[^']*'|[^\s,;]+)"
)
_BEARER = re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]+")
_COMMON_TOKENS = re.compile(
    r"\b(?:gsk_[A-Za-z0-9_-]{8,}|sk-[A-Za-z0-9_-]{8,}|"
    r"tvly-[A-Za-z0-9_-]{8,})\b"
)


def known_secrets() -> tuple[str, ...]:
    """Return configured credential values without exposing their names or values."""
    names = (
        "GROQ_API_KEY",
        "OPENAI_API_KEY",
        "TAVILY_API_KEY",
        "ALPHA_VANTAGE_API_KEY",
    )
    return tuple(value for name in names if (value := os.environ.get(name)))


def redact(value: Any, secrets: tuple[str, ...] | None = None) -> Any:
    """Recursively redact credential-like fields and values."""
    if secrets is None:
        secrets = known_secrets()
    if isinstance(value, Mapping):
        redacted: dict[Any, Any] = {}
        for key, item in value.items():
            safe_key = redact(key, secrets)
            redacted[safe_key] = (
                _REDACTED if _SENSITIVE_FIELD.search(str(key)) else redact(item, secrets)
            )
        return redacted
    if isinstance(value, (list, tuple, set)):
        return [redact(item, secrets) for item in value]
    if isinstance(value, bytes):
        value = value.decode("utf-8", errors="replace")
    if isinstance(value, str):
        text = value
        for secret in secrets:
            text = text.replace(secret, _REDACTED)
        text = _ASSIGNED_CREDENTIAL.sub(r"\1\2" + _REDACTED, text)
        text = _BEARER.sub("Bearer " + _REDACTED, text)
        return _COMMON_TOKENS.sub(_REDACTED, text)
    return value
