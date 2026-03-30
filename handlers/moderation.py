import json
import html as html_mod
from aiogram import Router, F, types, Bot
from aiogram.filters import Command

from config import ADMIN_IDS
import database as db
from keyboards.inline import post_button_kb

router = Router()


def _is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


def _format_post(ad: dict) -> str:
    city_tag = f"#{ad['city'].replace('-', '').replace(' ', '_')}"
    username = ad.get("username")
    author = f"@{username}" if username else "Аноним"
    phone = html_mod.escape(ad.get("phone", ""))
    desc = html_mod.escape(ad["description"])
    contact_line = f"📞 {phone}" if phone else ""
    return (
        f"{city_tag}\n\n"
        f"📌 <b>{html_mod.escape(ad['ad_type'])}</b> | {html_mod.escape(ad['category'])}\n\n"
        f"{desc}\n\n"
        f"——————————\n"
        f"👤 {author}\n"
        f"{contact_line}"
    ).strip()


# --- Approve: publish to group ---
@router.callback_query(F.data.startswith("mod:approve:"))
async def approve_ad(callback: types.CallbackQuery, bot: Bot):
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    ad_id = int(callback.data.split(":")[2])
    ad = await db.get_ad(ad_id)
    if not ad:
        await callback.answer("Объявление не найдено", show_alert=True)
        return

    if ad["status"] != "pending":
        await callback.answer("Уже обработано", show_alert=True)
        return

    group = await db.get_active_group()
    if not group:
        await callback.message.edit_text(
            f"⚠️ Группа не настроена! Используйте /setgroup"
        )
        await callback.answer()
        return

    group_id = group["chat_id"]
    topic_id = group.get("topic_id")
    send_kwargs = {"message_thread_id": topic_id} if topic_id else {}

    post_text = _format_post(ad)
    media_list = json.loads(ad["media"]) if ad["media"] else []
    me = await bot.get_me()
    button_kb = post_button_kb(me.username)

    msg = None
    if media_list:
        media_group = []
        for i, m in enumerate(media_list):
            if m["type"] == "photo":
                media_group.append(
                    types.InputMediaPhoto(
                        media=m["file_id"],
                        caption=post_text if i == 0 else None,
                        parse_mode="HTML" if i == 0 else None,
                    )
                )
            elif m["type"] == "video":
                media_group.append(
                    types.InputMediaVideo(
                        media=m["file_id"],
                        caption=post_text if i == 0 else None,
                        parse_mode="HTML" if i == 0 else None,
                    )
                )
        if media_group:
            messages = await bot.send_media_group(group_id, media_group, **send_kwargs)
            msg = messages[0] if messages else None
            await bot.send_message(
                group_id, "⬇️",
                reply_markup=button_kb, **send_kwargs,
            )
    else:
        msg = await bot.send_message(
            group_id, post_text, parse_mode="HTML",
            reply_markup=button_kb, **send_kwargs,
        )

    message_id = msg.message_id if msg else None
    await db.update_ad_status(ad_id, "approved")
    if message_id:
        import aiosqlite
        async with aiosqlite.connect(db.DB_PATH) as conn:
            await conn.execute(
                "UPDATE ads SET message_id = ?, published_at = datetime('now') WHERE id = ?",
                (message_id, ad_id),
            )
            await conn.commit()

    await callback.message.edit_text(
        f"✅ Объявление #{ad_id} опубликовано в группе!"
    )

    # notify author
    try:
        await bot.send_message(
            ad["user_id"],
            f"🎉 Ваше объявление <b>#{ad_id}</b> одобрено и опубликовано!",
            parse_mode="HTML",
        )
    except Exception:
        pass

    await callback.answer("Опубликовано!")


# --- Reject ---
@router.callback_query(F.data.startswith("mod:reject:"))
async def reject_ad(callback: types.CallbackQuery, bot: Bot):
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    ad_id = int(callback.data.split(":")[2])
    ad = await db.get_ad(ad_id)
    if not ad:
        await callback.answer("Объявление не найдено", show_alert=True)
        return

    if ad["status"] != "pending":
        await callback.answer("Уже обработано", show_alert=True)
        return

    await db.update_ad_status(ad_id, "rejected")
    await callback.message.edit_text(f"❌ Объявление #{ad_id} отклонено.")

    try:
        await bot.send_message(
            ad["user_id"],
            f"❌ Ваше объявление <b>#{ad_id}</b> отклонено модератором.",
            parse_mode="HTML",
        )
    except Exception:
        pass

    await callback.answer("Отклонено")


# --- Ban author ---
@router.callback_query(F.data.startswith("mod:ban:"))
async def ban_ad_author(callback: types.CallbackQuery, bot: Bot):
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    ad_id = int(callback.data.split(":")[2])
    ad = await db.get_ad(ad_id)
    if not ad:
        await callback.answer("Объявление не найдено", show_alert=True)
        return

    await db.set_user_ban(ad["user_id"], True)
    await db.update_ad_status(ad_id, "rejected")

    await callback.message.edit_text(
        f"⛔ Автор {ad['user_id']} забанен, объявление #{ad_id} отклонено."
    )
    await callback.answer("Забанен")


# --- /pending ---
@router.message(Command("pending"))
async def cmd_pending(message: types.Message):
    if not _is_admin(message.from_user.id):
        return

    import aiosqlite
    async with aiosqlite.connect(db.DB_PATH) as conn:
        conn.row_factory = aiosqlite.Row
        cursor = await conn.execute(
            "SELECT * FROM ads WHERE status = 'pending' ORDER BY created_at ASC LIMIT 10"
        )
        ads = [dict(row) async for row in cursor]

    if not ads:
        await message.answer("✅ Нет объявлений на модерации.")
        return

    from keyboards.inline import moderation_kb
    for ad in ads:
        media_count = len(json.loads(ad["media"])) if ad["media"] else 0
        text = (
            f"📨 <b>Объявление #{ad['id']}</b>\n\n"
            f"🏙 Город: {ad['city']}\n"
            f"📌 Тип: {ad['ad_type']}\n"
            f"📂 Категория: {ad['category']}\n"
            f"🖼 Медиа: {media_count} файл(ов)\n"
            f"📝 {ad['description']}\n"
            f"📞 Телефон: {ad.get('phone', 'нет')}\n\n"
            f"👤 @{ad.get('username') or 'N/A'} (ID: {ad['user_id']})"
        )
        await message.answer(text, parse_mode="HTML", reply_markup=moderation_kb(ad["id"]))


# --- /ban, /unban ---
@router.message(Command("ban"))
async def cmd_ban(message: types.Message):
    if not _is_admin(message.from_user.id):
        return
    args = message.text.split()
    if len(args) < 2:
        await message.answer("Использование: /ban <user_id>")
        return
    try:
        user_id = int(args[1])
    except ValueError:
        await message.answer("⚠️ Неверный ID.")
        return
    await db.set_user_ban(user_id, True)
    await message.answer(f"⛔ Пользователь {user_id} заблокирован.")


@router.message(Command("unban"))
async def cmd_unban(message: types.Message):
    if not _is_admin(message.from_user.id):
        return
    args = message.text.split()
    if len(args) < 2:
        await message.answer("Использование: /unban <user_id>")
        return
    try:
        user_id = int(args[1])
    except ValueError:
        await message.answer("⚠️ Неверный ID.")
        return
    await db.set_user_ban(user_id, False)
    await message.answer(f"✅ Пользователь {user_id} разблокирован.")
