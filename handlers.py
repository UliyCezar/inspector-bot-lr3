# handlers.py
# Обработчики команд, кнопок и загруженных файлов.

import logging

from aiogram import Router, Bot, F
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery

import analytics
import keyboards
import session
from config import MAX_FILE_SIZE

router = Router()

WELCOME = "Инспектор Мира. Я анализирую сохранения игры Sandbox Grid. Выберите действие:"
HELP = (
    "Команды:\n"
    "/start - главное меню\n"
    "/upload - загрузить world_save.json\n"
    "/stats - моя статистика\n"
    "/top - рейтинг игроков\n"
    "/watch - включить или выключить уведомления\n"
    "/help - эта справка"
)
UPLOAD_TEXT = "Пришлите файл world_save.json из папки игры."


class BotStates(StatesGroup):
    menu = State()            # пользователь в меню
    waiting_file = State()    # бот ждёт файл сохранения


async def edit_screen(bot: Bot, chat_id, message_id, text, keyboard):
    # Меняем текст экрана. Если сообщение удалено, отправляем новое
    # и запоминаем его номер в сессии.
    try:
        await bot.edit_message_text(text, chat_id=chat_id, message_id=message_id,
                                    reply_markup=keyboard)
    except TelegramBadRequest as e:
        if "message is not modified" in str(e):
            return
        logging.info("Экран не удалось изменить: %s", e)
        msg = await bot.send_message(chat_id, text, reply_markup=keyboard)
        session.update_session(chat_id, "message_id", msg.message_id)


async def show_screen(message: Message, text, keyboard):
    # Показываем экран в ответ на команду: правим прошлый экран или создаём первый
    s = session.get_session(message.from_user.id)
    if s["message_id"] is None:
        msg = await message.answer(text, reply_markup=keyboard)
        session.update_session(message.from_user.id, "message_id", msg.message_id)
    else:
        await edit_screen(message.bot, message.chat.id, s["message_id"], text, keyboard)


async def notify_watchers(bot: Bot, user_id, name):
    # Сообщаем подписчикам, что кто-то загрузил новое сохранение
    for watcher in session.get_watchers():
        if watcher == user_id:
            continue
        try:
            await bot.send_message(watcher, "Новое сохранение от игрока " + name + ". Смотрите /top")
        except Exception as e:
            logging.warning("Не удалось отправить уведомление %s: %s", watcher, e)


def stats_screen(user_id):
    data = analytics.load_player_file(user_id)
    if data is None:
        return "Вы ещё не загружали сохранение. Нажмите /upload."
    return analytics.stats_text(data)


def watch_screen(user_id):
    # Переключаем подписку и возвращаем текст для экрана
    s = session.get_session(user_id)
    watching = not s["watching"]
    session.update_session(user_id, "watching", watching)
    logging.info("Пользователь %s: уведомления %s", user_id, "включены" if watching else "выключены")
    if watching:
        return "Уведомления включены. Вы узнаете о новых загрузках других игроков."
    return "Уведомления выключены."


# --- Команды ---

@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.set_state(BotStates.menu)
    session.update_session(message.from_user.id, "name", message.from_user.full_name)
    logging.info("Пользователь %s: /start", message.from_user.id)
    msg = await message.answer(WELCOME, reply_markup=keyboards.main_menu())
    session.update_session(message.from_user.id, "message_id", msg.message_id)


@router.message(Command("help"))
async def cmd_help(message: Message):
    await show_screen(message, HELP, keyboards.back_menu())


@router.message(Command("top"))
async def cmd_top(message: Message):
    await show_screen(message, analytics.top_text(), keyboards.back_menu())


@router.message(Command("stats"))
async def cmd_stats(message: Message):
    await show_screen(message, stats_screen(message.from_user.id), keyboards.back_menu())


@router.message(Command("watch"))
async def cmd_watch(message: Message):
    await show_screen(message, watch_screen(message.from_user.id), keyboards.back_menu())


@router.message(Command("upload"))
async def cmd_upload(message: Message, state: FSMContext):
    await state.set_state(BotStates.waiting_file)
    await show_screen(message, UPLOAD_TEXT, keyboards.back_menu())


# --- Кнопки ---

@router.callback_query(F.data == "menu")
async def cb_menu(callback: CallbackQuery, state: FSMContext):
    await state.set_state(BotStates.menu)
    await callback.message.edit_text(WELCOME, reply_markup=keyboards.main_menu())
    await callback.answer()


@router.callback_query(F.data == "top")
async def cb_top(callback: CallbackQuery):
    await callback.message.edit_text(analytics.top_text(), reply_markup=keyboards.back_menu())
    await callback.answer()


@router.callback_query(F.data == "stats")
async def cb_stats(callback: CallbackQuery):
    await callback.message.edit_text(stats_screen(callback.from_user.id),
                                     reply_markup=keyboards.back_menu())
    await callback.answer()


@router.callback_query(F.data == "help")
async def cb_help(callback: CallbackQuery):
    await callback.message.edit_text(HELP, reply_markup=keyboards.back_menu())
    await callback.answer()


@router.callback_query(F.data == "watch")
async def cb_watch(callback: CallbackQuery):
    await callback.message.edit_text(watch_screen(callback.from_user.id),
                                     reply_markup=keyboards.back_menu())
    await callback.answer()


@router.callback_query(F.data == "upload")
async def cb_upload(callback: CallbackQuery, state: FSMContext):
    await state.set_state(BotStates.waiting_file)
    await callback.message.edit_text(UPLOAD_TEXT, reply_markup=keyboards.back_menu())
    await callback.answer()


# --- Приём файла ---

@router.message(BotStates.waiting_file, F.document)
async def receive_file(message: Message, state: FSMContext, bot: Bot):
    user_id = message.from_user.id
    doc = message.document
    if doc.file_name is None or not doc.file_name.endswith(".json") or doc.file_size > MAX_FILE_SIZE:
        text = "Нужен файл .json размером до 1 МБ. Пришлите world_save.json."
    else:
        file = await bot.download(doc)
        text_data = file.read().decode("utf-8", errors="replace")
        data, error = analytics.validate_save(text_data)
        if error is not None:
            text = "Файл не принят: " + error + ". Пришлите другой файл."
            logging.warning("Пользователь %s: файл отклонён: %s", user_id, error)
        else:
            analytics.save_player_file(user_id, text_data)
            await state.set_state(BotStates.menu)
            name = str(data.get("player_name", "Игрок"))
            text = "Сохранение принято!\n\n" + analytics.stats_text(data)
            logging.info("Пользователь %s: сохранение принято", user_id)
            await notify_watchers(bot, user_id, name)
    s = session.get_session(user_id)
    if s["message_id"] is None:
        await show_screen(message, text, keyboards.back_menu())
    else:
        await edit_screen(bot, message.chat.id, s["message_id"], text, keyboards.back_menu())


@router.message(BotStates.waiting_file)
async def waiting_file_other(message: Message):
    # В состоянии ожидания прислали не файл
    await show_screen(message, "Это не файл. " + UPLOAD_TEXT, keyboards.back_menu())
