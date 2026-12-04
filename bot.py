import asyncio
import logging

from aiogram import Bot, Dispatcher, F, Router
from aiogram.exceptions import TelegramNetworkError
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

# Токен выдаёт @BotFather в Telegram. Вставьте его между кавычками.
BOT_TOKEN = "9198823123:AAFKiHkSjLqwz56jLlgz7t96pR_swFANkso"

QUESTIONS = [
    {
        "text": "1. Какая столица Франции?",
        "options": ["Берлин", "Париж", "Рим"],
        "correct": 1,
    },
    {
        "text": "2. Сколько планет в Солнечной системе?",
        "options": ["7", "8", "9"],
        "correct": 1,
    },
    {
        "text": "3. Какой язык используется в этом боте?",
        "options": ["Java", "Python", "Go"],
        "correct": 1,
    },
]

# Прогресс каждого пользователя: номер вопроса и число правильных ответов.
progress: dict[int, dict[str, int]] = {}

router = Router()


def question_keyboard(question_index: int) -> InlineKeyboardMarkup:
    buttons = [
        [
            InlineKeyboardButton(
                text=option,
                callback_data=f"answer:{question_index}:{option_index}",
            )
        ]
        for option_index, option in enumerate(QUESTIONS[question_index]["options"])
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def question_text(question_index: int) -> str:
    return QUESTIONS[question_index]["text"]


@router.message(CommandStart())
async def start(message: Message) -> None:
    user_id = message.from_user.id
    progress[user_id] = {"index": 0, "score": 0}
    name = message.from_user.first_name or "друг"
    await message.answer(
        f"Привет, {name}!\n"
        "Это короткий тест из 3 вопросов. Выбери ответ кнопкой под сообщением."
    )
    await message.answer(
        question_text(0),
        reply_markup=question_keyboard(0),
    )


@router.callback_query(F.data.startswith("answer:"))
async def answer(callback: CallbackQuery) -> None:
    user_id = callback.from_user.id
    state = progress.get(user_id)
    if state is None:
        await callback.answer("Сначала отправь /start")
        return

    _, question_index_raw, option_index_raw = callback.data.split(":")
    question_index = int(question_index_raw)
    option_index = int(option_index_raw)

    if question_index != state["index"]:
        await callback.answer("Этот вопрос уже пройден")
        return

    question = QUESTIONS[question_index]
    is_correct = option_index == question["correct"]
    if is_correct:
        state["score"] += 1

    state["index"] += 1
    await callback.answer("Верно!" if is_correct else "Неверно")

    if state["index"] < len(QUESTIONS):
        await callback.message.answer(
            question_text(state["index"]),
            reply_markup=question_keyboard(state["index"]),
        )
        return

    score = state["score"]
    total = len(QUESTIONS)
    await callback.message.answer(
        f"Тест закончен. Правильных ответов: {score} из {total}.\n"
        "Чтобы пройти ещё раз, отправь /start."
    )
    progress.pop(user_id, None)


async def main() -> None:
    if not BOT_TOKEN or BOT_TOKEN == "ВСТАВЬТЕ_ТОКЕН_СЮДА":
        raise SystemExit(
            "Вставьте токен бота в BOT_TOKEN в начале файла bot.py и запустите снова."
        )

    logging.basicConfig(level=logging.INFO)
    dispatcher = Dispatcher()
    dispatcher.include_router(router)
    while True:
        bot = Bot(BOT_TOKEN)
        try:
            await dispatcher.start_polling(bot)
            return
        except TelegramNetworkError:
            logging.warning("Нет связи с Telegram, повтор через 5 секунд")
            await asyncio.sleep(5)


if __name__ == "__main__":
    asyncio.run(main())
