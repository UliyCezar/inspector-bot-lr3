# session.py
# Сессии пользователей. Все сессии лежат в одном файле data/sessions.json,
# у каждого пользователя своя запись по его user_id.

import json

from config import DATA_DIR, SESSIONS_FILE


def load_sessions():
    if not SESSIONS_FILE.exists():
        return {}
    with open(SESSIONS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_sessions(sessions):
    DATA_DIR.mkdir(exist_ok=True)
    with open(SESSIONS_FILE, "w", encoding="utf-8") as f:
        json.dump(sessions, f, ensure_ascii=False, indent=2)


def get_session(user_id):
    # Возвращает сессию пользователя, а если её нет, создаёт новую
    sessions = load_sessions()
    key = str(user_id)
    if key not in sessions:
        sessions[key] = {"name": "", "watching": False, "message_id": None}
        save_sessions(sessions)
    return sessions[key]


def update_session(user_id, field, value):
    sessions = load_sessions()
    key = str(user_id)
    if key not in sessions:
        sessions[key] = {"name": "", "watching": False, "message_id": None}
    sessions[key][field] = value
    save_sessions(sessions)


def get_watchers():
    # user_id всех, кто подписан на уведомления
    sessions = load_sessions()
    return [int(key) for key, s in sessions.items() if s["watching"]]
