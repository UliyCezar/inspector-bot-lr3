# config.py
# Настройки бота. Токен читается из файла .env и в коде не хранится.

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

BOT_TOKEN = os.getenv("BOT_TOKEN")

DATA_DIR = BASE_DIR / "data"
SAVES_DIR = DATA_DIR / "saves"        # сохранения игроков: <user_id>.json
BACKUPS_DIR = DATA_DIR / "backups"    # прошлые сохранения: <user_id>.json
SESSIONS_FILE = DATA_DIR / "sessions.json"
LOG_FILE = BASE_DIR / "bot.log"

WORLD_SIZE = 50
MAX_FILE_SIZE = 1024 * 1024   # сохранения больше 1 МБ не принимаем
