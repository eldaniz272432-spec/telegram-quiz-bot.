import asyncio
import logging

from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from bot.api_client import fetch_api_health
from bot.config import get_bot_settings

router = Router()
logger = logging.getLogger(__name__)


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    name = message.from_user.first_name if message.from_user else "друг"
    await message.answer(
        f"Привет, {name}! Это MY PATH — SPORT QUEST.\n"
        "Скоро здесь будет онбординг родителя и ребёнка через Backend API.\n"
        "Проверка API: команда /api_health"
    )


@router.message(Command("api_health"))
async def cmd_api_health(message: Message) -> None:
    try:
        payload = await fetch_api_health()
        await message.answer(f"Backend API: {payload}")
    except Exception as exc:
        logger.exception("API health check failed")
        await message.answer(
            "Не удалось связаться с Backend API. Запустите PostgreSQL и uvicorn."
            f"\nОшибка: {exc}"
        )


async def main() -> None:
    settings = get_bot_settings()
    if not settings.bot_token:
        raise SystemExit("Задайте BOT_TOKEN в файле .env")

    logging.basicConfig(level=logging.INFO)
    bot = Bot(settings.bot_token)
    dispatcher = Dispatcher()
    dispatcher.include_router(router)
    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())