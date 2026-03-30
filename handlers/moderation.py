from aiogram import Router, F, types, Bot
from aiogram.filters import Command

from config import ADMIN_IDS, GROUP_ID
import database as db

router = Router()


def _is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


@router.callback_query(F.data.startswith("adm:delete:"))
async def delete_ad(callback: types.CallbackQuery, bot: Bot):
    if not _is_admin(callback.from_user.id):
        await callback.answer("\u26d4 \u041d\u0435\u0442 \u0434\u043e\u0441\u0442\u0443\u043f\u0430", show_alert=True)
        return

    ad_id = int(callback.data.split(":")[2])
    message_id = await db.delete_ad_message_id(ad_id)

    if message_id:
        try:
            await bot.delete_message(GROUP_ID, message_id)
        except Exception:
            pass

    ad = await db.get_ad(ad_id)
    if ad:
        try:
            await bot.send_message(
                ad["user_id"],
                f"\u274c \u0412\u0430\u0448\u0435 \u043e\u0431\u044a\u044f\u0432\u043b\u0435\u043d\u0438\u0435 <b>#{ad_id}</b> \u0431\u044b\u043b\u043e \u0443\u0434\u0430\u043b\u0435\u043d\u043e \u043c\u043e\u0434\u0435\u0440\u0430\u0442\u043e\u0440\u043e\u043c.",
                parse_mode="HTML",
            )
        except Exception:
            pass

    await callback.message.edit_text(f"\u274c \u041e\u0431\u044a\u044f\u0432\u043b\u0435\u043d\u0438\u0435 #{ad_id} \u0443\u0434\u0430\u043b\u0435\u043d\u043e.")
    await callback.answer("\u0423\u0434\u0430\u043b\u0435\u043d\u043e")


@router.callback_query(F.data.startswith("adm:ban:"))
async def ban_ad_author(callback: types.CallbackQuery, bot: Bot):
    if not _is_admin(callback.from_user.id):
        await callback.answer("\u26d4 \u041d\u0435\u0442 \u0434\u043e\u0441\u0442\u0443\u043f\u0430", show_alert=True)
        return

    ad_id = int(callback.data.split(":")[2])
    ad = await db.get_ad(ad_id)
    if not ad:
        await callback.answer("\u041e\u0431\u044a\u044f\u0432\u043b\u0435\u043d\u0438\u0435 \u043d\u0435 \u043d\u0430\u0439\u0434\u0435\u043d\u043e", show_alert=True)
        return

    await db.set_user_ban(ad["user_id"], True)
    message_id = await db.delete_ad_message_id(ad_id)
    if message_id:
        try:
            await bot.delete_message(GROUP_ID, message_id)
        except Exception:
            pass

    await callback.message.edit_text(
        f"\u26d4 \u0410\u0432\u0442\u043e\u0440 {ad['user_id']} \u0437\u0430\u0431\u0430\u043d\u0435\u043d, \u043e\u0431\u044a\u044f\u0432\u043b\u0435\u043d\u0438\u0435 #{ad_id} \u0443\u0434\u0430\u043b\u0435\u043d\u043e."
    )
    await callback.answer("\u0417\u0430\u0431\u0430\u043d\u0435\u043d")


@router.message(Command("ban"))
async def cmd_ban(message: types.Message):
    if not _is_admin(message.from_user.id):
        return
    args = message.text.split()
    if len(args) < 2:
        await message.answer("\u0418\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u0435: /ban <user_id>")
        return
    try:
        user_id = int(args[1])
    except ValueError:
        await message.answer("\u26a0\ufe0f \u041d\u0435\u0432\u0435\u0440\u043d\u044b\u0439 ID.")
        return
    await db.set_user_ban(user_id, True)
    await message.answer(f"\u26d4 \u041f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044c {user_id} \u0437\u0430\u0431\u043b\u043e\u043a\u0438\u0440\u043e\u0432\u0430\u043d.")


@router.message(Command("unban"))
async def cmd_unban(message: types.Message):
    if not _is_admin(message.from_user.id):
        return
    args = message.text.split()
    if len(args) < 2:
        await message.answer("\u0418\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u0435: /unban <user_id>")
        return
    try:
        user_id = int(args[1])
    except ValueError:
        await message.answer("\u26a0\ufe0f \u041d\u0435\u0432\u0435\u0440\u043d\u044b\u0439 ID.")
        return
    await db.set_user_ban(user_id, False)
    await message.answer(f"\u2705 \u041f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044c {user_id} \u0440\u0430\u0437\u0431\u043b\u043e\u043a\u0438\u0440\u043e\u0432\u0430\u043d.")
