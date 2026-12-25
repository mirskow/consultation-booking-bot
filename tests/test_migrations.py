from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path

import pytest
from alembic.config import Config

from app.config import DATABASE_URL_ENV, TEST_DATABASE_URL_ENV
from app.logging_setup import redact_sensitive

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"
SYNTHETIC_DATABASE_URL = (
    "postgresql+asyncpg://bot_user:synthetic-password@db.example:5432/bot_db"
)


def run_alembic(
    *args: str,
    env_overrides: Mapping[str, str | None] | None = None,
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if env_overrides is not None:
        for name, value in env_overrides.items():
            if value is None:
                env.pop(name, None)
            else:
                env[name] = value

    return subprocess.run(
        [sys.executable, "-m", "alembic", "-c", str(ALEMBIC_INI), *args],
        cwd=PROJECT_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.fixture
def test_database_url() -> str:
    value = os.environ.get(TEST_DATABASE_URL_ENV)
    if value is None or not value.strip():
        pytest.skip(
            f"{TEST_DATABASE_URL_ENV} is not set; "
            "skipping Alembic PostgreSQL integration test"
        )
    if value == os.environ.get(DATABASE_URL_ENV):
        pytest.fail(
            f"{TEST_DATABASE_URL_ENV} must differ from {DATABASE_URL_ENV}"
        )
    return value


def test_alembic_config_contains_no_database_url() -> None:
    contents = ALEMBIC_INI.read_text(encoding="utf-8")
    config = Config(str(ALEMBIC_INI))

    assert "sqlalchemy.url" not in contents
    assert config.get_main_option("sqlalchemy.url") is None
    assert Path(config.get_main_option("script_location")) == (
        PROJECT_ROOT / "migrations"
    )


def test_alembic_requires_database_url() -> None:
    result = run_alembic(
        "current",
        env_overrides={DATABASE_URL_ENV: None},
    )

    assert result.returncode != 0
    assert "DATABASE_URL is required" in result.stderr


def test_alembic_offline_mode_uses_project_configuration() -> None:
    result = run_alembic(
        "upgrade",
        "head",
        "--sql",
        env_overrides={DATABASE_URL_ENV: SYNTHETIC_DATABASE_URL},
    )

    assert result.returncode == 0, redact_sensitive(result.stderr)
    assert "synthetic-password" not in result.stdout
    assert "synthetic-password" not in result.stderr


def test_alembic_connects_to_test_postgresql(
    test_database_url: str,
) -> None:
    result = run_alembic(
        "upgrade",
        "head",
        env_overrides={DATABASE_URL_ENV: test_database_url},
    )

    assert result.returncode == 0, redact_sensitive(result.stderr)
