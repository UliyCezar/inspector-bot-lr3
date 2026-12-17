# bot.py
# Точка входа: запуск Telegram-бота "Инспектор Мира" (ЛР 3, вариант 24).

import asyncio
import logging

from aiogram import Bot, Dispatcher

from config import BOT_TOKEN, LOG_FILE
from handlers import router


async def main():
    logging.basicConfig(
        filename=LOG_FILE,
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        encoding="utf-8",
    )
    if not BOT_TOKEN:
        print("Не задан BOT_TOKEN. Создайте файл .env по образцу .env.example")
        return

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)

    logging.info("Бот запущен")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())