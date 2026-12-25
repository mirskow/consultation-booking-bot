from __future__ import annotations

import io
import logging
import sys
from pathlib import Path

import pytest

from app.config import (
    ConfigurationError,
    load_settings,
    normalize_log_level,
)
from app.logging_setup import (
    RedactingFormatter,
    configure_logging,
    redact_sensitive,
)

SYNTHETIC_PASSWORD = "synthetic-password"
SYNTHETIC_DB_URL = (
    f"postgresql+asyncpg://bot_user:{SYNTHETIC_PASSWORD}@db.example:5432/bot_db"
)
SYNTHETIC_TEST_DB_URL = (
    f"postgresql+asyncpg://bot_user:{SYNTHETIC_PASSWORD}"
    "@db.example:5432/bot_db_test"
)
SYNTHETIC_TELEGRAM_TOKEN = "123456789:" + "A" * 35


def make_env(**overrides: str | None) -> dict[str, str]:
    env = {"DATABASE_URL": SYNTHETIC_DB_URL}
    for name, value in overrides.items():
        if value is None:
            env.pop(name, None)
        else:
            env[name] = value
    return env


def test_load_settings_returns_valid_values() -> None:
    env = make_env(
        TEST_DATABASE_URL=SYNTHETIC_TEST_DB_URL,
        TELEGRAM_BOT_TOKEN=SYNTHETIC_TELEGRAM_TOKEN,
        LOG_LEVEL="info",
    )

    settings = load_settings(env)

    assert settings.database_url == SYNTHETIC_DB_URL
    assert settings.test_database_url == SYNTHETIC_TEST_DB_URL
    assert settings.telegram_bot_token == SYNTHETIC_TELEGRAM_TOKEN
    assert settings.log_level == "INFO"


def test_log_level_defaults_to_info() -> None:
    assert load_settings(make_env()).log_level == "INFO"


def test_normalize_log_level_accepts_lowercase_and_whitespace() -> None:
    assert normalize_log_level(" debug ") == "DEBUG"


def test_invalid_log_level_raises_clear_error() -> None:
    with pytest.raises(ConfigurationError, match="LOG_LEVEL must be one of"):
        load_settings(make_env(LOG_LEVEL="VERBOSE"))


@pytest.mark.parametrize("value", [None, "", "   "])
def test_missing_database_url_raises(value: str | None) -> None:
    with pytest.raises(ConfigurationError, match="DATABASE_URL is required"):
        load_settings(make_env(DATABASE_URL=value))


@pytest.mark.parametrize(
    ("url", "expected_message"),
    [
        ("postgresql://user:secret@localhost/db", "scheme"),
        ("postgresql+asyncpg://localhost/db", "host and username"),
        ("postgresql+asyncpg://user:secret@localhost/", "database name"),
        ("postgresql+asyncpg://user:secret@localhost:notaport/db", "not a valid URL"),
        ("postgresql+asyncpg://user:secret@localhost:5432/db name", "whitespace"),
        ("postgresql+asyncpg://user:secret@localhost:5432//", "database name"),
        (
            "postgresql+asyncpg://user:secret@localhost:5432/db/extra",
            "database name",
        ),
    ],
)
def test_invalid_database_url_does_not_expose_credentials(
    url: str, expected_message: str
) -> None:
    with pytest.raises(ConfigurationError) as exc_info:
        load_settings(make_env(DATABASE_URL=url))

    message = str(exc_info.value)
    assert expected_message in message
    assert "secret" not in message


def test_missing_telegram_token_is_allowed_when_optional() -> None:
    assert load_settings(make_env()).telegram_bot_token is None


@pytest.mark.parametrize("value", [None, "", "   "])
def test_missing_required_telegram_token_raises(value: str | None) -> None:
    with pytest.raises(ConfigurationError, match="TELEGRAM_BOT_TOKEN is required"):
        load_settings(
            make_env(TELEGRAM_BOT_TOKEN=value),
            require_telegram_token=True,
        )


def test_invalid_telegram_token_does_not_expose_value() -> None:
    invalid_token = "not-a-valid-token"

    with pytest.raises(
        ConfigurationError, match="TELEGRAM_BOT_TOKEN has an invalid format"
    ) as exc_info:
        load_settings(make_env(TELEGRAM_BOT_TOKEN=invalid_token))

    assert invalid_token not in str(exc_info.value)


@pytest.mark.parametrize("value", [None, "", "   "])
def test_missing_required_test_database_url_raises(value: str | None) -> None:
    with pytest.raises(ConfigurationError, match="TEST_DATABASE_URL is required"):
        load_settings(
            make_env(TEST_DATABASE_URL=value),
            require_test_database_url=True,
        )


def test_test_database_url_is_optional_but_validated_when_present() -> None:
    assert load_settings(make_env()).test_database_url is None

    with pytest.raises(ConfigurationError) as exc_info:
        load_settings(
            make_env(TEST_DATABASE_URL="postgresql+asyncpg://user:secret@localhost/")
        )
    assert "TEST_DATABASE_URL" in str(exc_info.value)
    assert "secret" not in str(exc_info.value)


def test_settings_repr_hides_secrets() -> None:
    settings = load_settings(
        make_env(
            TEST_DATABASE_URL=SYNTHETIC_TEST_DB_URL,
            TELEGRAM_BOT_TOKEN=SYNTHETIC_TELEGRAM_TOKEN,
        )
    )

    rendered = repr(settings)

    assert "<redacted>" in rendered
    assert SYNTHETIC_DB_URL not in rendered
    assert SYNTHETIC_TEST_DB_URL not in rendered
    assert SYNTHETIC_TELEGRAM_TOKEN not in rendered
    assert SYNTHETIC_PASSWORD not in rendered
    assert "INFO" in rendered
    assert str(settings) == rendered


def test_load_settings_does_not_read_dotenv_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / ".env").write_text(
        f"DATABASE_URL={SYNTHETIC_DB_URL}\n", encoding="utf-8"
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(ConfigurationError, match="DATABASE_URL is required"):
        load_settings()


def test_redact_sensitive_removes_secrets_and_labelled_personal_data() -> None:
    message = "\n".join(
        [
            f"db={SYNTHETIC_DB_URL} token={SYNTHETIC_TELEGRAM_TOKEN}",
            "password=topsecret",
            "email=client@example.com",
            "telegram_id=987654321",
            "phone=+79990000000",
            "Authorization: Bearer abc123",
            "Bearer standalone-secret",
        ]
    )

    redacted = redact_sensitive(message)

    for secret in (
        SYNTHETIC_DB_URL,
        SYNTHETIC_TELEGRAM_TOKEN,
        "topsecret",
        "client@example.com",
        "987654321",
        "+79990000000",
        "abc123",
        "standalone-secret",
    ):
        assert secret not in redacted
    assert "postgresql+asyncpg://<redacted>" in redacted
    assert "password=<redacted>" in redacted
    assert "telegram_id=<redacted>" in redacted
    assert "Authorization: Bearer <redacted>" in redacted
    assert "Bearer <redacted>" in redacted


@pytest.mark.parametrize(
    ("message", "expected_scheme"),
    [
        (
            "{'Authorization': 'Basic dXNlcjpwYXNz'}",
            "Basic",
        ),
        (
            '{"Authorization": "Basic dXNlcjpwYXNz"}',
            "Basic",
        ),
        (
            '{"Authorization": "Bearer abc.def-123"}',
            "Bearer",
        ),
        (
            "Authorization: Basic dXNlcjpwYXNz",
            "Basic",
        ),
    ],
)
def test_redact_authorization_credentials_in_quoted_and_dict_formats(
    message: str, expected_scheme: str
) -> None:
    redacted = redact_sensitive(message)

    assert "dXNlcjpwYXNz" not in redacted
    assert "abc.def-123" not in redacted
    assert f"{expected_scheme} <redacted>" in redacted
    assert "Authorization" in redacted


@pytest.mark.parametrize("key", ["password", "token", "secret"])
def test_redact_unquoted_secret_with_spaces_redacts_remainder_of_line(
    key: str,
) -> None:
    message = f"prefix {key}=first second third\nnext=value"

    redacted = redact_sensitive(message)

    assert "first" not in redacted
    assert "second" not in redacted
    assert "third" not in redacted
    assert f"{key}=<redacted>" in redacted
    assert "next=value" in redacted


def test_redact_quoted_secret_with_spaces() -> None:
    redacted = redact_sensitive('{"password": "first second"}')

    assert "first" not in redacted
    assert "second" not in redacted
    assert "<redacted>" in redacted


def test_formatter_redacts_message_and_exception() -> None:
    formatter = RedactingFormatter("%(message)s")
    try:
        raise RuntimeError(f"connection failed: {SYNTHETIC_DB_URL}")
    except RuntimeError:
        record = logging.LogRecord(
            name="test",
            level=logging.ERROR,
            pathname=__file__,
            lineno=1,
            msg="token=%s",
            args=(SYNTHETIC_TELEGRAM_TOKEN,),
            exc_info=sys.exc_info(),
        )

    formatted = formatter.format(record)

    assert SYNTHETIC_DB_URL not in formatted
    assert SYNTHETIC_TELEGRAM_TOKEN not in formatted
    assert "<redacted>" in formatted


def test_configure_logging_sets_level_and_redacts_output() -> None:
    root_logger = logging.getLogger()
    original_handlers = tuple(root_logger.handlers)
    original_level = root_logger.level
    stream = io.StringIO()

    try:
        configure_logging("DEBUG", stream=stream)
        logger = logging.getLogger("tests.logging")
        logger.debug("db=%s token=%s", SYNTHETIC_DB_URL, SYNTHETIC_TELEGRAM_TOKEN)
        output = stream.getvalue()
    finally:
        root_logger.handlers.clear()
        for handler in original_handlers:
            root_logger.addHandler(handler)
        root_logger.setLevel(original_level)

    assert "DEBUG" in output
    assert SYNTHETIC_DB_URL not in output
    assert SYNTHETIC_TELEGRAM_TOKEN not in output
    assert "postgresql+asyncpg://<redacted>" in output
