from __future__ import annotations

import os

import pytest

from app.config import DATABASE_URL_ENV, TEST_DATABASE_URL_ENV


@pytest.fixture
def test_database_url() -> str:
    """Return a separate test database URL or skip integration tests."""
    value = os.environ.get(TEST_DATABASE_URL_ENV)
    if value is None or not value.strip():
        pytest.skip(
            f"{TEST_DATABASE_URL_ENV} is not set; "
            "integration tests require a separate PostgreSQL test database"
        )
    if value == os.environ.get(DATABASE_URL_ENV):
        pytest.fail(
            f"{TEST_DATABASE_URL_ENV} must differ from {DATABASE_URL_ENV}"
        )
    return value
