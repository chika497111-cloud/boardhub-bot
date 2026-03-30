from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from config import CITIES, AD_TYPES, CATEGORIES


def cities_kb() -> InlineKeyboardMarkup:
    buttons = []
    row = []
    for city in CITIES:
        row.append(InlineKeyboardButton(text=city, callback_data=f"city:{city}"))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def ad_types_kb() -> InlineKeyboardMarkup:
    buttons = []
    row = []
    for t in AD_TYPES:
        row.append(InlineKeyboardButton(text=t, callback_data=f"type:{t}"))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def categories_kb(ad_type: str) -> InlineKeyboardMarkup:
    cats = CATEGORIES.get(ad_type, ["Без категории"])
    buttons = [
        [InlineKeyboardButton(text=cat, callback_data=f"cat:{cat}")]
        for cat in cats
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def media_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="\u2705 Готово", callback_data="media:done"),
            InlineKeyboardButton(text="\u23e9 Пропустить", callback_data="media:skip"),
        ],
    ])


def media_cancel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="\u2705 Готово", callback_data="media:done"),
            InlineKeyboardButton(text="\u274c Убрать последнее", callback_data="media:undo"),
        ],
    ])


def confirm_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="\u2705 Разместить", callback_data="ad:confirm"),
            InlineKeyboardButton(text="\u274c Отменить", callback_data="ad:cancel"),
        ],
    ])


def rules_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="\u2705 Согласен, разместить", callback_data="ad:accept_rules")],
        [InlineKeyboardButton(text="\u274c Отменить", callback_data="ad:cancel")],
    ])


def post_button_kb(bot_username: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="\ud83d\udcdd Разместить объявление",
            url=f"https://t.me/{bot_username}?start=new",
        )],
    ])


def admin_post_kb(ad_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="\u274c Удалить", callback_data=f"adm:delete:{ad_id}"),
            InlineKeyboardButton(text="\u26d4 Бан автора", callback_data=f"adm:ban:{ad_id}"),
        ],
    ])
