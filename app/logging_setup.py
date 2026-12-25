"""Standard-library logging setup with regex-based secret redaction.

Redaction is a safety net applied to the final text produced by
RedactingFormatter. It recognizes common database URLs, Telegram tokens,
Authorization headers, labeled secrets and labeled personal data. It cannot
reliably detect arbitrary unlabeled personal data.

Unquoted secret values redact the remainder of the line, including any
following fields on that line. Quoted values redact only the quoted value.
Only handlers using RedactingFormatter are covered; configure_logging installs
it on the root logger handler.
"""

from __future__ import annotations

import logging
import re
import sys
from typing import TextIO

from app.config import normalize_log_level

DEFAULT_LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"

_LOG_LEVEL_NUMBERS = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}

_REDACTION_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(r"(?i)\b(postgres(?:ql)?(?:\+[a-z0-9]+)?://)[^\s'\"<>]+"),
        r"\1<redacted>",
    ),
    (
        re.compile(r"\b[0-9]+:[A-Za-z0-9_-]{20,}\b"),
        "<redacted>",
    ),
    (
        re.compile(
            r"(?i)([\"']?Authorization[\"']?\s*[:=]\s*[\"']?)"
            r"(Bearer|Basic)\s+([^\s\"',;}\]]+)"
        ),
        r"\1\2 <redacted>",
    ),
    (
        re.compile(
            r"(?i)([\"']?Authorization[\"']?\s*[:=]\s*[\"']?)"
            r"(?!(?:\s|[\"'])*(?:Bearer|Basic)\s+)"
            r"(?:\"[^\"\r\n]*\"|'[^'\r\n]*'|[^\r\n]+)"
        ),
        r"\1<redacted>",
    ),
    (
        re.compile(r"(?i)\bBearer\s+\S+"),
        "Bearer <redacted>",
    ),
    (
        re.compile(
            r"(?i)([\"']?)(password|passwd|pwd|token|secret|"
            r"api[_-]?key)\1\s*([:=])\s*"
            r"(?:\"[^\"\r\n]*\"|'[^'\r\n]*'|[^\r\n]+)"
        ),
        r"\1\2\1\3<redacted>",
    ),
    (
        re.compile(
            r"(?i)([\"']?)(telegram_id|phone|email)\1\s*([:=])\s*"
            r"(?:\"[^\"]*\"|'[^']*'|[^\s,;]+)"
        ),
        r"\1\2\1\3<redacted>",
    ),
    (
        re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
        "<email>",
    ),
)


def redact_sensitive(text: str) -> str:
    redacted = text
    for pattern, replacement in _REDACTION_PATTERNS:
        redacted = pattern.sub(replacement, redacted)
    return redacted


class RedactingFormatter(logging.Formatter):
    """Formatter that redacts secrets and labelled personal data."""

    def format(self, record: logging.LogRecord) -> str:
        return redact_sensitive(super().format(record))


def configure_logging(level: str | int, *, stream: TextIO | None = None) -> None:
    if isinstance(level, str):
        numeric_level = _LOG_LEVEL_NUMBERS[normalize_log_level(level)]
    else:
        numeric_level = level

    handler = logging.StreamHandler(stream if stream is not None else sys.stderr)
    handler.setFormatter(RedactingFormatter(DEFAULT_LOG_FORMAT))

    root_logger = logging.getLogger()
    for existing_handler in tuple(root_logger.handlers):
        root_logger.removeHandler(existing_handler)
    root_logger.setLevel(numeric_level)
    root_logger.addHandler(handler)
