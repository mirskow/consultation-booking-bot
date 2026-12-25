"""Environment-based application configuration."""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from urllib.parse import urlsplit

DATABASE_URL_ENV = "DATABASE_URL"
TEST_DATABASE_URL_ENV = "TEST_DATABASE_URL"
TELEGRAM_BOT_TOKEN_ENV = "TELEGRAM_BOT_TOKEN"
LOG_LEVEL_ENV = "LOG_LEVEL"

DEFAULT_LOG_LEVEL = "INFO"
LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")
_ALLOWED_LOG_LEVELS = frozenset(LOG_LEVELS)

_BOT_TOKEN_PATTERN = re.compile(r"^[0-9]+:[A-Za-z0-9_-]{20,}$")
_REQUIRED_DATABASE_SCHEME = "postgresql+asyncpg"


class ConfigurationError(ValueError):
    """Raised when environment configuration is missing or invalid."""


def normalize_log_level(value: str) -> str:
    normalized = value.strip().upper()
    if normalized not in _ALLOWED_LOG_LEVELS:
        allowed = ", ".join(LOG_LEVELS)
        raise ConfigurationError(f"LOG_LEVEL must be one of: {allowed}")
    return normalized


def _required_value(environ: Mapping[str, str], name: str) -> str:
    value = environ.get(name)
    if value is None or value.strip() == "":
        raise ConfigurationError(f"{name} is required")
    return value


def _optional_value(environ: Mapping[str, str], name: str) -> str | None:
    value = environ.get(name)
    if value is None or value.strip() == "":
        return None
    return value


def _validate_database_url(name: str, value: str) -> str:
    if any(character.isspace() for character in value):
        raise ConfigurationError(f"{name} must not contain whitespace")

    try:
        parsed = urlsplit(value)
        hostname = parsed.hostname
        username = parsed.username
        port = parsed.port
    except ValueError:
        raise ConfigurationError(f"{name} is not a valid URL") from None

    if parsed.scheme != _REQUIRED_DATABASE_SCHEME:
        raise ConfigurationError(
            f"{name} must use the {_REQUIRED_DATABASE_SCHEME} scheme"
        )
    if not hostname or not username:
        raise ConfigurationError(f"{name} must include a host and username")
    database_name = parsed.path.removeprefix("/")
    if not database_name or not database_name.strip("/"):
        raise ConfigurationError(f"{name} must include a database name")
    if "/" in database_name:
        raise ConfigurationError(f"{name} has an invalid database name")
    if port is not None and not 1 <= port <= 65535:
        raise ConfigurationError(f"{name} has an invalid port")
    return value


def _validate_telegram_bot_token(value: str) -> str:
    if _BOT_TOKEN_PATTERN.fullmatch(value) is None:
        raise ConfigurationError(
            "TELEGRAM_BOT_TOKEN has an invalid format; "
            "expected '<numeric_id>:<token>'"
        )
    return value


@dataclass(frozen=True, repr=False)
class Settings:
    database_url: str = field(repr=False)
    test_database_url: str | None = field(default=None, repr=False)
    telegram_bot_token: str | None = field(default=None, repr=False)
    log_level: str = DEFAULT_LOG_LEVEL

    def __repr__(self) -> str:
        def masked(value: str | None) -> str:
            return "<redacted>" if value is not None else "None"

        return (
            f"Settings(database_url={masked(self.database_url)}, "
            f"test_database_url={masked(self.test_database_url)}, "
            f"telegram_bot_token={masked(self.telegram_bot_token)}, "
            f"log_level={self.log_level!r})"
        )


def load_settings(
    environ: Mapping[str, str] | None = None,
    *,
    require_telegram_token: bool = False,
    require_test_database_url: bool = False,
) -> Settings:
    source = os.environ if environ is None else environ

    database_url = _validate_database_url(
        DATABASE_URL_ENV, _required_value(source, DATABASE_URL_ENV)
    )

    telegram_token_value = _optional_value(source, TELEGRAM_BOT_TOKEN_ENV)
    if telegram_token_value is None:
        if require_telegram_token:
            raise ConfigurationError(f"{TELEGRAM_BOT_TOKEN_ENV} is required")
        telegram_bot_token = None
    else:
        telegram_bot_token = _validate_telegram_bot_token(telegram_token_value)

    test_database_url_value = _optional_value(source, TEST_DATABASE_URL_ENV)
    if test_database_url_value is None:
        if require_test_database_url:
            raise ConfigurationError(f"{TEST_DATABASE_URL_ENV} is required")
        test_database_url = None
    else:
        test_database_url = _validate_database_url(
            TEST_DATABASE_URL_ENV, test_database_url_value
        )

    log_level_value = _optional_value(source, LOG_LEVEL_ENV)
    log_level = (
        DEFAULT_LOG_LEVEL
        if log_level_value is None
        else normalize_log_level(log_level_value)
    )

    return Settings(
        database_url=database_url,
        test_database_url=test_database_url,
        telegram_bot_token=telegram_bot_token,
        log_level=log_level,
    )
