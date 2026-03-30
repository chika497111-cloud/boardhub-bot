import json
from aiogram import Router, F, types, Bot
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from config import ADMIN_IDS, GROUP_ID, TOPIC_ID, COOLDOWN_SECONDS, MAX_MEDIA, RULES_TEXT
import database as db
from keyboards.inline import (
    cities_kb, ad_types_kb, categories_kb, media_kb,
    media_cancel_kb, rules_kb, post_button_kb, admin_post_kb,
)

router = Router()


class AdForm(StatesGroup):
    city = State()
    custom_city = State()
    ad_type = State()
    category = State()
    media = State()
    description = State()
    phone = State()
    rules = State()
    preview = State()


def format_post(data: dict, username: str | None) -> str:
    city_tag = f"#{data['city'].replace('-', '').replace(' ', '_')}"
    author = f"@{username}" if username else "\u0410\u043d\u043e\u043d\u0438\u043c"
    phone = data.get("phone", "")
    contact_line = f"\ud83d\udcde {phone}" if phone else ""
    return (
        f"{city_tag}\n\n"
        f"\ud83d\udccc <b>{data['ad_type']}</b> | {data['category']}\n\n"
        f"{data['description']}\n\n"
        f"\u2014\u2014\u2014\u2014\u2014\u2014\u2014\u2014\u2014\u2014\n"
        f"\ud83d\udc64 {author}\n"
        f"{contact_line}"
    ).strip()


def format_preview(data: dict) -> str:
    media_count = len(data.get("media", []))
    media_text = f"{media_count} \u0444\u0430\u0439\u043b(\u043e\u0432)" if media_count else "\u043d\u0435\u0442"
    phone = data.get("phone", "\u043d\u0435 \u0443\u043a\u0430\u0437\u0430\u043d")
    return (
        f"\ud83d\udd0e <b>\u041f\u0440\u0435\u0434\u043f\u0440\u043e\u0441\u043c\u043e\u0442\u0440:</b>\n\n"
        f"\ud83c\udfd9 \u0413\u043e\u0440\u043e\u0434: {data['city']}\n"
        f"\ud83d\udccc \u0422\u0438\u043f: {data['ad_type']}\n"
        f"\ud83d\udcc2 \u041a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u044f: {data['category']}\n"
        f"\ud83d\uddbc \u041c\u0435\u0434\u0438\u0430: {media_text}\n"
        f"\ud83d\udcdd {data['description']}\n"
        f"\ud83d\udcde \u0422\u0435\u043b\u0435\u0444\u043e\u043d: {phone}"
    )


@router.message(Command("new"))
async def cmd_new(message: types.Message, state: FSMContext):
    if await db.is_user_banned(message.from_user.id):
        await message.answer("\u26d4 \u0412\u044b \u0437\u0430\u0431\u043b\u043e\u043a\u0438\u0440\u043e\u0432\u0430\u043d\u044b.")
        return

    remaining = await db.check_cooldown(message.from_user.id, COOLDOWN_SECONDS)
    if remaining > 0:
        m, s = divmod(remaining, 60)
        await message.answer(f"\u23f3 \u041f\u043e\u0434\u043e\u0436\u0434\u0438\u0442\u0435 {m} \u043c\u0438\u043d. {s} \u0441\u0435\u043a.")
        return

    await state.clear()
    await state.set_state(AdForm.city)
    await message.answer(
        "\ud83c\udfd9 <b>\u0412\u044b\u0431\u0435\u0440\u0438\u0442\u0435 \u0433\u043e\u0440\u043e\u0434:</b>",
        parse_mode="HTML",
        reply_markup=cities_kb(),
    )


@router.message(Command("cancel"))
async def cmd_cancel(message: types.Message, state: FSMContext):
    current = await state.get_state()
    if current is None:
        await message.answer("\u041d\u0435\u0447\u0435\u0433\u043e \u043e\u0442\u043c\u0435\u043d\u044f\u0442\u044c.")
        return
    await state.clear()
    await message.answer("\u274c \u0421\u043e\u0437\u0434\u0430\u043d\u0438\u0435 \u043e\u0442\u043c\u0435\u043d\u0435\u043d\u043e.")


# --- Step 1: City ---
@router.callback_query(AdForm.city, F.data.startswith("city:"))
async def process_city(callback: types.CallbackQuery, state: FSMContext):
    city = callback.data.split(":", 1)[1]
    if city == "\u0414\u0440\u0443\u0433\u043e\u0439":
        await state.set_state(AdForm.custom_city)
        await callback.message.edit_text("\ud83c\udfd9 \u0412\u0432\u0435\u0434\u0438\u0442\u0435 \u043d\u0430\u0437\u0432\u0430\u043d\u0438\u0435 \u0433\u043e\u0440\u043e\u0434\u0430:")
        await callback.answer()
        return
    await state.update_data(city=city)
    await state.set_state(AdForm.ad_type)
    await callback.message.edit_text(
        f"\u2705 \u0413\u043e\u0440\u043e\u0434: <b>{city}</b>\n\n\ud83d\udccc \u0412\u044b\u0431\u0435\u0440\u0438\u0442\u0435 \u0442\u0438\u043f \u043e\u0431\u044a\u044f\u0432\u043b\u0435\u043d\u0438\u044f:",
        parse_mode="HTML",
        reply_markup=ad_types_kb(),
    )
    await callback.answer()


@router.message(AdForm.custom_city)
async def process_custom_city(message: types.Message, state: FSMContext):
    if not message.text or len(message.text) > 50:
        await message.answer("\u26a0\ufe0f \u041d\u0430\u0437\u0432\u0430\u043d\u0438\u0435 \u0434\u043e 50 \u0441\u0438\u043c\u0432\u043e\u043b\u043e\u0432.")
        return
    await state.update_data(city=message.text.strip())
    await state.set_state(AdForm.ad_type)
    await message.answer(
        "\ud83d\udccc \u0412\u044b\u0431\u0435\u0440\u0438\u0442\u0435 \u0442\u0438\u043f \u043e\u0431\u044a\u044f\u0432\u043b\u0435\u043d\u0438\u044f:",
        reply_markup=ad_types_kb(),
    )


# --- Step 2: Ad type ---
@router.callback_query(AdForm.ad_type, F.data.startswith("type:"))
async def process_ad_type(callback: types.CallbackQuery, state: FSMContext):
    ad_type = callback.data.split(":", 1)[1]
    await state.update_data(ad_type=ad_type)
    await state.set_state(AdForm.category)
    await callback.message.edit_text(
        f"\u2705 \u0422\u0438\u043f: <b>{ad_type}</b>\n\n\ud83d\udcc2 \u0412\u044b\u0431\u0435\u0440\u0438\u0442\u0435 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u044e:",
        parse_mode="HTML",
        reply_markup=categories_kb(ad_type),
    )
    await callback.answer()


# --- Step 3: Category ---
@router.callback_query(AdForm.category, F.data.startswith("cat:"))
async def process_category(callback: types.CallbackQuery, state: FSMContext):
    category = callback.data.split(":", 1)[1]
    await state.update_data(category=category, media=[])
    await state.set_state(AdForm.media)
    await callback.message.edit_text(
        f"\u2705 \u041a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u044f: <b>{category}</b>\n\n"
        f"\ud83d\uddbc \u041e\u0442\u043f\u0440\u0430\u0432\u044c\u0442\u0435 \u0444\u043e\u0442\u043e \u0438\u043b\u0438 \u0432\u0438\u0434\u0435\u043e (\u0434\u043e {MAX_MEDIA} \u0448\u0442.)\n"
        "\u041a\u043e\u0433\u0434\u0430 \u0437\u0430\u043a\u043e\u043d\u0447\u0438\u0442\u0435 \u2014 \u043d\u0430\u0436\u043c\u0438\u0442\u0435 <b>\u0413\u043e\u0442\u043e\u0432\u043e</b> \u0438\u043b\u0438 <b>\u041f\u0440\u043e\u043f\u0443\u0441\u0442\u0438\u0442\u044c</b>.",
        parse_mode="HTML",
        reply_markup=media_kb(),
    )
    await callback.answer()


# --- Step 4: Media ---
@router.message(AdForm.media, F.photo | F.video)
async def process_media(message: types.Message, state: FSMContext):
    data = await state.get_data()
    media_list = data.get("media", [])

    if len(media_list) >= MAX_MEDIA:
        await message.answer(f"\u26a0\ufe0f \u041c\u0430\u043a\u0441\u0438\u043c\u0443\u043c {MAX_MEDIA} \u0444\u0430\u0439\u043b\u043e\u0432.")
        return

    if message.photo:
        media_list.append({"type": "photo", "file_id": message.photo[-1].file_id})
    elif message.video:
        media_list.append({"type": "video", "file_id": message.video.file_id})

    await state.update_data(media=media_list)
    await message.answer(
        f"\u2705 \u0414\u043e\u0431\u0430\u0432\u043b\u0435\u043d\u043e: {len(media_list)}/{MAX_MEDIA}",
        reply_markup=media_cancel_kb(),
    )


@router.callback_query(AdForm.media, F.data == "media:undo")
async def undo_media(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    media_list = data.get("media", [])
    if media_list:
        media_list.pop()
        await state.update_data(media=media_list)
    count = len(media_list)
    kb = media_cancel_kb() if count > 0 else media_kb()
    await callback.message.edit_text(
        f"\ud83d\uddbc \u041c\u0435\u0434\u0438\u0430: {count}/{MAX_MEDIA}. \u041e\u0442\u043f\u0440\u0430\u0432\u044c\u0442\u0435 \u0435\u0449\u0451 \u0438\u043b\u0438 \u043d\u0430\u0436\u043c\u0438\u0442\u0435 \u043a\u043d\u043e\u043f\u043a\u0443.",
        reply_markup=kb,
    )
    await callback.answer("\u0423\u0434\u0430\u043b\u0435\u043d\u043e")


@router.callback_query(AdForm.media, F.data.in_({"media:done", "media:skip"}))
async def done_media(callback: types.CallbackQuery, state: FSMContext):
    await state.set_state(AdForm.description)
    await callback.message.edit_text(
        "\ud83d\udcdd \u041d\u0430\u043f\u0438\u0448\u0438\u0442\u0435 \u0442\u0435\u043a\u0441\u0442 \u043e\u0431\u044a\u044f\u0432\u043b\u0435\u043d\u0438\u044f (\u0434\u043e 1000 \u0441\u0438\u043c\u0432\u043e\u043b\u043e\u0432):"
    )
    await callback.answer()


# --- Step 5: Description ---
@router.message(AdForm.description)
async def process_description(message: types.Message, state: FSMContext):
    if not message.text or len(message.text) > 1000:
        await message.answer("\u26a0\ufe0f \u0422\u0435\u043a\u0441\u0442 \u0434\u043e 1000 \u0441\u0438\u043c\u0432\u043e\u043b\u043e\u0432.")
        return
    await state.update_data(description=message.text)
    await state.set_state(AdForm.phone)
    await message.answer("\ud83d\udcde \u0412\u0432\u0435\u0434\u0438\u0442\u0435 \u043d\u043e\u043c\u0435\u0440 \u0442\u0435\u043b\u0435\u0444\u043e\u043d\u0430 \u0434\u043b\u044f \u0441\u0432\u044f\u0437\u0438:")


# --- Step 6: Phone ---
@router.message(AdForm.phone)
async def process_phone(message: types.Message, state: FSMContext):
    if not message.text or len(message.text) > 30:
        await message.answer("\u26a0\ufe0f \u0412\u0432\u0435\u0434\u0438\u0442\u0435 \u043d\u043e\u043c\u0435\u0440 \u0442\u0435\u043b\u0435\u0444\u043e\u043d\u0430.")
        return
    await state.update_data(phone=message.text.strip())
    data = await state.get_data()
    await state.set_state(AdForm.rules)
    await message.answer(
        f"{format_preview(data)}\n\n"
        f"\u2014\u2014\u2014\u2014\u2014\u2014\u2014\u2014\u2014\u2014\n"
        f"{RULES_TEXT}",
        parse_mode="HTML",
        reply_markup=rules_kb(),
    )


# --- Step 7: Rules + Confirm ---
@router.callback_query(AdForm.rules, F.data == "ad:accept_rules")
async def accept_rules(callback: types.CallbackQuery, state: FSMContext):
    await state.set_state(AdForm.preview)
    data = await state.get_data()
    await callback.message.edit_text(
        f"{format_preview(data)}\n\n"
        "\u2705 \u041f\u0440\u0430\u0432\u0438\u043b\u0430 \u043f\u0440\u0438\u043d\u044f\u0442\u044b. \u041f\u043e\u0434\u0442\u0432\u0435\u0440\u0434\u0438\u0442\u0435 \u043f\u0443\u0431\u043b\u0438\u043a\u0430\u0446\u0438\u044e:",
        parse_mode="HTML",
        reply_markup=confirm_kb(),
    )
    await callback.answer()


@router.callback_query(F.data == "ad:cancel")
async def cancel_ad(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("\u274c \u041e\u0442\u043c\u0435\u043d\u0435\u043d\u043e.")
    await callback.answer()


@router.callback_query(AdForm.preview, F.data == "ad:confirm")
async def confirm_ad(callback: types.CallbackQuery, state: FSMContext, bot: Bot):
    data = await state.get_data()
    content_hash = db.compute_hash(data["description"])

    if await db.is_duplicate(content_hash):
        await callback.message.edit_text("\u26a0\ufe0f \u0422\u0430\u043a\u043e\u0435 \u043e\u0431\u044a\u044f\u0432\u043b\u0435\u043d\u0438\u0435 \u0443\u0436\u0435 \u0441\u0443\u0449\u0435\u0441\u0442\u0432\u0443\u0435\u0442.")
        await state.clear()
        await callback.answer()
        return

    username = callback.from_user.username
    post_text = format_post(data, username)
    media_list = data.get("media", [])
    me = await bot.get_me()
    button_kb = post_button_kb(me.username)

    send_kwargs = {"message_thread_id": TOPIC_ID} if TOPIC_ID else {}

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
            messages = await bot.send_media_group(GROUP_ID, media_group, **send_kwargs)
            msg = messages[0] if messages else None
            await bot.send_message(
                GROUP_ID,
                "\u2b07\ufe0f",
                reply_markup=button_kb,
                **send_kwargs,
            )
    else:
        msg = await bot.send_message(
            GROUP_ID, post_text, parse_mode="HTML",
            reply_markup=button_kb, **send_kwargs,
        )

    message_id = msg.message_id if msg else None
    media_json = json.dumps(media_list, ensure_ascii=False)

    ad_id = await db.save_ad(
        user_id=callback.from_user.id,
        username=username,
        city=data["city"],
        ad_type=data["ad_type"],
        category=data["category"],
        description=data["description"],
        phone=data.get("phone", ""),
        media=media_json,
        content_hash=content_hash,
        message_id=message_id,
    )

    await callback.message.edit_text(
        f"\ud83c\udf89 \u041e\u0431\u044a\u044f\u0432\u043b\u0435\u043d\u0438\u0435 #{ad_id} \u043e\u043f\u0443\u0431\u043b\u0438\u043a\u043e\u0432\u0430\u043d\u043e!"
    )
    await state.clear()

    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(
                admin_id,
                f"\ud83d\udce8 <b>\u041d\u043e\u0432\u043e\u0435 \u043e\u0431\u044a\u044f\u0432\u043b\u0435\u043d\u0438\u0435 #{ad_id}</b>\n\n"
                f"{format_preview(data)}\n\n"
                f"\ud83d\udc64 @{username or 'N/A'} (ID: {callback.from_user.id})",
                parse_mode="HTML",
                reply_markup=admin_post_kb(ad_id),
            )
        except Exception:
            pass

    await callback.answer("\u041e\u043f\u0443\u0431\u043b\u0438\u043a\u043e\u0432\u0430\u043d\u043e!")


# --- /my command ---
@router.message(Command("my"))
async def cmd_my(message: types.Message):
    import aiosqlite
    async with aiosqlite.connect(db.DB_PATH) as conn:
        conn.row_factory = aiosqlite.Row
        cursor = await conn.execute(
            "SELECT id, city, ad_type, description, status, created_at "
            "FROM ads WHERE user_id = ? ORDER BY created_at DESC LIMIT 10",
            (message.from_user.id,),
        )
        rows = [dict(r) async for r in cursor]

    if not rows:
        await message.answer("\ud83d\udcad \u0423 \u0432\u0430\u0441 \u043f\u043e\u043a\u0430 \u043d\u0435\u0442 \u043e\u0431\u044a\u044f\u0432\u043b\u0435\u043d\u0438\u0439. \u041d\u0430\u0436\u043c\u0438\u0442\u0435 /new")
        return

    status_map = {"published": "\u2705", "deleted": "\u274c"}
    lines = []
    for r in rows:
        icon = status_map.get(r["status"], "\u2753")
        desc = r["description"][:40] + ("..." if len(r["description"]) > 40 else "")
        lines.append(f"{icon} #{r['id']} [{r['city']}] {desc}")

    await message.answer(
        "\ud83d\udccb <b>\u0412\u0430\u0448\u0438 \u043e\u0431\u044a\u044f\u0432\u043b\u0435\u043d\u0438\u044f:</b>\n\n" + "\n".join(lines),
        parse_mode="HTML",
    )
