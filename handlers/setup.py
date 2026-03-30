from aiogram import Router, F, types, Bot
from aiogram.filters import Command, ChatMemberUpdatedFilter, IS_NOT_MEMBER, IS_MEMBER, ADMINISTRATOR

from config import ADMIN_IDS
import database as db

router = Router()


# --- Track bot added/removed from groups ---
@router.my_chat_member(ChatMemberUpdatedFilter(member_status_changed=IS_NOT_MEMBER >> (IS_MEMBER | ADMINISTRATOR)))
async def bot_added_to_group(event: types.ChatMemberUpdated):
    chat = event.chat
    if chat.type not in ("group", "supergroup"):
        return
    await db.add_group(chat.id, chat.title or "Без названия")
    for admin_id in ADMIN_IDS:
        try:
            await event.bot.send_message(
                admin_id,
                f"✅ Бот добавлен в группу: <b>{chat.title}</b>\n\n"
                "Чтобы выбрать её для публикации объявлений, нажмите /setgroup",
                parse_mode="HTML",
            )
        except Exception:
            pass


@router.my_chat_member(ChatMemberUpdatedFilter(member_status_changed=(IS_MEMBER | ADMINISTRATOR) >> IS_NOT_MEMBER))
async def bot_removed_from_group(event: types.ChatMemberUpdated):
    chat = event.chat
    if chat.type not in ("group", "supergroup"):
        return
    await db.remove_group(chat.id)


# --- /setgroup — choose active group ---
@router.message(Command("setgroup"))
async def cmd_setgroup(message: types.Message):
    if message.from_user.id not in ADMIN_IDS:
        return

    groups = await db.get_groups()
    if not groups:
        await message.answer(
            "⚠️ Бот не добавлен ни в одну группу.\n"
            "Добавьте бота в группу как администратора, затем повторите /setgroup"
        )
        return

    from keyboards.inline import groups_kb
    await message.answer(
        "📂 <b>Выберите группу</b> для публикации объявлений:",
        parse_mode="HTML",
        reply_markup=groups_kb(groups),
    )


@router.callback_query(F.data.startswith("setgroup:"))
async def process_setgroup(callback: types.CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    chat_id = int(callback.data.split(":")[1])
    await db.set_active_group(chat_id)
    groups = await db.get_groups()
    group = next((g for g in groups if g["chat_id"] == chat_id), None)
    title = group["title"] if group else str(chat_id)

    await callback.message.edit_text(
        f"✅ Группа <b>{title}</b> выбрана для публикации!\n\n"
        "Если группа с темами (форум) — напишите <b>/settopic</b> "
        "в нужной теме группы, чтобы бот публиковал именно туда.",
        parse_mode="HTML",
    )
    await callback.answer("Готово!")


# --- /settopic — set topic in group ---
@router.message(Command("settopic"))
async def cmd_settopic(message: types.Message):
    if message.from_user.id not in ADMIN_IDS:
        return

    if message.chat.type not in ("group", "supergroup"):
        await message.answer(
            "⚠️ Эту команду нужно писать в теме группы, "
            "куда бот должен публиковать объявления."
        )
        return

    topic_id = message.message_thread_id
    chat_id = message.chat.id

    active = await db.get_active_group()
    if not active or active["chat_id"] != chat_id:
        await db.set_active_group(chat_id)

    await db.set_group_topic(chat_id, topic_id)

    if topic_id:
        await message.answer(f"✅ Тема установлена (ID: {topic_id}). Объявления будут публиковаться сюда.")
    else:
        await message.answer("✅ Объявления будут публиковаться в основной чат группы.")
