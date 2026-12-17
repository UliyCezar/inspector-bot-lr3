# keyboards.py
# Инлайн-кнопки бота.

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Рейтинг", callback_data="top"),
         InlineKeyboardButton(text="Моя статистика", callback_data="stats")],
        [InlineKeyboardButton(text="Загрузить сохранение", callback_data="upload")],
        [InlineKeyboardButton(text="Уведомления", callback_data="watch")],
        [InlineKeyboardButton(text="Помощь", callback_data="help")],
    ])


def back_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Назад в меню", callback_data="menu")],
    ])
