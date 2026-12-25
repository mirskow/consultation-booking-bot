from __future__ import annotations

import asyncio

import pytest
from aiogram import Bot, Dispatcher

from app.bot.main import (
    create_bot,
    create_dispatcher,
    main,
    run_bot,
)
from app.config import ConfigurationError

SYNTHETIC_DATABASE_URL = (
    "postgresql+asyncpg://bot_user:synthetic-password"
    "@db.example:5432/bot_db"
)
SYNTHETIC_TELEGRAM_TOKEN = "123456789:" + "A" * 35


@pytest.mark.asyncio
async def test_create_bot_and_dispatcher_without_network() -> None:
    bot = create_bot(SYNTHETIC_TELEGRAM_TOKEN)
    try:
        dispatcher = create_dispatcher()

        assert isinstance(bot, Bot)
        assert isinstance(dispatcher, Dispatcher)
        assert dispatcher.message.handlers == []
    finally:
        await bot.session.close()


@pytest.mark.asyncio
async def test_run_bot_starts_polling_and_closes_session(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    bot = create_bot(SYNTHETIC_TELEGRAM_TOKEN)
    dispatcher = create_dispatcher()
    started = asyncio.Event()
    close_calls = 0
    original_close = bot.session.close

    async def fake_start_polling(started_bot: Bot, **kwargs: object) -> None:
        assert started_bot is bot
        assert kwargs == {"close_bot_session": False}
        started.set()

    async def close_session() -> None:
        nonlocal close_calls
        close_calls += 1
        await original_close()

    monkeypatch.setattr(dispatcher, "start_polling", fake_start_polling)
    monkeypatch.setattr(bot.session, "close", close_session)

    await run_bot(bot, dispatcher)

    assert started.is_set()
    assert close_calls == 1


def test_main_requires_telegram_bot_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DATABASE_URL", SYNTHETIC_DATABASE_URL)
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)

    with pytest.raises(ConfigurationError, match="TELEGRAM_BOT_TOKEN is required"):
        main()
