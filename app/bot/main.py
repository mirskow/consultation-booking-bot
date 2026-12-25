"""Telegram bot entry point.

Manual polling check:
1. Set DATABASE_URL to a valid local or test PostgreSQL URL and set
   TELEGRAM_BOT_TOKEN to a local test bot token.
2. From the project root run: python -m app.bot.main
3. Confirm the process starts polling, then stop it with Ctrl+C and verify
   that it exits cleanly.
"""

from __future__ import annotations

import asyncio

from aiogram import Bot, Dispatcher

from app.config import (
    ConfigurationError,
    TELEGRAM_BOT_TOKEN_ENV,
    load_settings,
)
from app.logging_setup import configure_logging


def create_bot(token: str) -> Bot:
    """Create a Telegram bot instance."""
    return Bot(token=token)


def create_dispatcher() -> Dispatcher:
    """Create a dispatcher without user handlers."""
    return Dispatcher()


async def run_bot(bot: Bot, dispatcher: Dispatcher) -> None:
    """Run polling and close the bot session on shutdown."""
    async with bot:
        await dispatcher.start_polling(bot, close_bot_session=False)


def main() -> None:
    """Load configuration and run the Telegram bot."""
    settings = load_settings(require_telegram_token=True)
    bot_token = settings.telegram_bot_token
    if bot_token is None:
        raise ConfigurationError(f"{TELEGRAM_BOT_TOKEN_ENV} is required")

    configure_logging(settings.log_level)
    bot = create_bot(bot_token)
    dispatcher = create_dispatcher()
    asyncio.run(run_bot(bot, dispatcher))


if __name__ == "__main__":
    main()
