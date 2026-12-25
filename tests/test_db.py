from __future__ import annotations

import os

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.config import DATABASE_URL_ENV, TEST_DATABASE_URL_ENV
from app.db.base import Base
from app.db.session import (
    create_database_engine,
    create_session_factory,
    dispose_engine,
)

SYNTHETIC_TEST_DATABASE_URL = (
    "postgresql+asyncpg://bot_user:synthetic-password"
    "@db.example:5432/bot_db_test"
)


@pytest.fixture
def test_database_url() -> str:
    value = os.environ.get(TEST_DATABASE_URL_ENV)
    if value is None or not value.strip():
        pytest.skip(
            f"{TEST_DATABASE_URL_ENV} is not set; "
            "skipping PostgreSQL integration test"
        )
    if value == os.environ.get(DATABASE_URL_ENV):
        pytest.fail(
            f"{TEST_DATABASE_URL_ENV} must differ from {DATABASE_URL_ENV}"
        )
    return value


def test_base_provides_metadata_for_migrations() -> None:
    assert Base.metadata.tables == {}


@pytest.mark.asyncio
async def test_create_database_engine_uses_asyncpg() -> None:
    engine = create_database_engine(SYNTHETIC_TEST_DATABASE_URL)
    try:
        assert isinstance(engine, AsyncEngine)
        assert engine.dialect.name == "postgresql"
        assert engine.dialect.driver == "asyncpg"
        assert engine.url.drivername == "postgresql+asyncpg"
        assert engine.url.username == "bot_user"
        assert engine.url.host == "db.example"
        assert engine.url.port == 5432
        assert engine.url.database == "bot_db_test"
    finally:
        await dispose_engine(engine)


@pytest.mark.asyncio
async def test_session_factory_creates_async_session() -> None:
    engine = create_database_engine(SYNTHETIC_TEST_DATABASE_URL)
    try:
        session_factory = create_session_factory(engine)
        async with session_factory() as session:
            assert isinstance(session, AsyncSession)
            assert session.bind is engine
    finally:
        await dispose_engine(engine)


@pytest.mark.asyncio
async def test_engine_connects_to_test_postgresql(
    test_database_url: str,
) -> None:
    engine = create_database_engine(test_database_url)
    try:
        session_factory = create_session_factory(engine)
        async with session_factory() as session:
            result = await session.execute(text("SELECT 1"))
            assert result.scalar_one() == 1
    finally:
        await dispose_engine(engine)
