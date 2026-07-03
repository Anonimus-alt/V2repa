from aiogram import Router, F
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from datetime import date
from functools import wraps

from config import ADMIN_ID
from keyboards.keyboards import (
    admin_menu_kb, admin_dates_kb, admin_slots_kb,
    admin_weekdays_kb, admin_timeslots_kb,
)
from database.models import (
    get_bookings_for_date, get_all_active_bookings,
    get_all_reviews, cancel_booking, get_booking_by_id,
    block_slot, unblock_slot, get_blocked_times, get_booked_times,
    get_working_days, set_working_day,
    get_time_slots, add_time_slot, remove_time_slot,
)
from niche_config import TIME_SLOTS
from states.states import AdminStates

router = Router()


def admin_only(func):
    @wraps(func)
    async def wrapper(event, **kwargs):
        uid = event.from_user.id if hasattr(event, "from_user") else None
        if uid != ADMIN_ID:
            return
        return await func(event, **kwargs)
    return wrapper


# ── /admin ───────────────────────────────────────────────

@router.message(Command("admin"))
@admin_only
async def admin_panel(message: Message):
    await message.answer("🔧 <b>Панель администратора</b>", reply_markup=admin_menu_kb())


# ── Записи на сегодня ─────────────────────────────────────

@router.callback_query(F.data == "adm:today")
@admin_only
async def adm_today(call: CallbackQuery):
    today = date.today().isoformat()
    bookings = await get_bookings_for_date(today)
    if not bookings:
        await call.message.edit_text("📅 Записей на сегодня нет.", reply_markup=admin_menu_kb())
        await call.answer()
        return
    lines = [f"📅 <b>Записи на {today}</b>\n"]
    for b in bookings:
        note = f"\n   📝 {b['note']}" if b["note"] else ""
        lines.append(
            f"• <b>#{b['id']}</b> {b['time']} — {b['service']}\n"
            f"  👤 {b['full_name']}"
            f"{' (@' + b['username'] + ')' if b['username'] else ''}"
            f"{note}"
        )
    await call.message.edit_text("\n".join(lines), reply_markup=admin_menu_kb())
    await call.answer()


# ── Все активные записи ───────────────────────────────────

@router.callback_query(F.data == "adm:all")
@admin_only
async def adm_all(call: CallbackQuery):
    bookings = await get_all_active_bookings()
    if not bookings:
        await call.message.edit_text("Активных записей нет.", reply_markup=admin_menu_kb())
        await call.answer()
        return
    lines = ["📋 <b>Все активные записи</b>\n"]
    for b in bookings:
        note = f" 📝{b['note']}" if b["note"] else ""
        lines.append(
            f"• <b>#{b['id']}</b> {b['date']} {b['time']} — {b['service']}\n"
            f"  👤 {b['full_name']}"
            f"{' (@' + b['username'] + ')' if b['username'] else ''}"
            f"{note}"
        )
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    for b in bookings:
        builder.button(
            text=f"❌ Отменить #{b['id']} ({b['date']} {b['time']})",
            callback_data=f"adm_cancel:{b['id']}"
        )
    builder.button(text="◀️ Назад", callback_data="adm:back")
    builder.adjust(1)
    await call.message.edit_text("\n".join(lines), reply_markup=builder.as_markup())
    await call.answer()


@router.callback_query(F.data.startswith("adm_cancel:"))
@admin_only
async def adm_cancel_booking(call: CallbackQuery):
    booking_id = int(call.data.split(":")[1])
    b = await get_booking_by_id(booking_id)
    if not b:
        await call.answer("Запись не найдена.", show_alert=True)
        return
    await cancel_booking(booking_id)
    try:
        from niche_config import TEXTS
        await call.bot.send_message(b["user_id"], TEXTS["booking_canceled_admin"])
    except Exception:
        pass
    await call.answer(f"Запись #{booking_id} отменена.", show_alert=True)
    bookings = await get_all_active_bookings()
    if not bookings:
        await call.message.edit_text("Активных записей нет.", reply_markup=admin_menu_kb())
        return
    await adm_all(call)


# ── Отзывы ───────────────────────────────────────────────

@router.callback_query(F.data == "adm:reviews")
@admin_only
async def adm_reviews(call: CallbackQuery):
    reviews = await get_all_reviews()
    if not reviews:
        await call.message.edit_text("Отзывов нет.", reply_markup=admin_menu_kb())
        await call.answer()
        return
    lines = ["⭐ <b>Последние отзывы</b>\n"]
    for r in reviews:
        stars = "⭐" * r["rating"]
        text = r["text"] or "—"
        lines.append(f"{stars} {r['full_name']}\n💬 {text}\n")
    await call.message.edit_text("\n".join(lines)[:4000], reply_markup=admin_menu_kb())
    await call.answer()


# ── Блокировка слотов ─────────────────────────────────────

@router.callback_query(F.data == "adm:block")
@admin_only
async def adm_block_menu(call: CallbackQuery):
    await call.message.edit_text(
        "Выберите дату для управления слотами:",
        reply_markup=admin_dates_kb()
    )
    await call.answer()


@router.callback_query(F.data.startswith("adm_date:"))
@admin_only
async def adm_choose_date(call: CallbackQuery):
    date_str = call.data.split(":", 1)[1]
    booked = await get_booked_times(date_str)
    blocked = await get_blocked_times(date_str)
    text = (
        f"📅 <b>{date_str}</b>\n\n"
        "🟢 свободно  🟡 занято  🔴 заблокировано\n"
        "Нажми на слот чтобы заблокировать/разблокировать:"
    )
    await call.message.edit_text(text, reply_markup=await admin_slots_kb(date_str, booked, blocked))
    await call.answer()


@router.callback_query(F.data.startswith("adm_block:"))
@admin_only
async def adm_block_slot(call: CallbackQuery):
    _, date_str, time_str = call.data.split(":", 2)
    await block_slot(date_str, time_str)
    booked = await get_booked_times(date_str)
    blocked = await get_blocked_times(date_str)
    await call.message.edit_reply_markup(reply_markup=await admin_slots_kb(date_str, booked, blocked))
    await call.answer(f"🔴 {time_str} заблокирован")


@router.callback_query(F.data.startswith("adm_unblock:"))
@admin_only
async def adm_unblock_slot(call: CallbackQuery):
    _, date_str, time_str = call.data.split(":", 2)
    await unblock_slot(date_str, time_str)
    booked = await get_booked_times(date_str)
    blocked = await get_blocked_times(date_str)
    await call.message.edit_reply_markup(reply_markup=await admin_slots_kb(date_str, booked, blocked))
    await call.answer(f"🟢 {time_str} разблокирован")


# ── Рабочие дни ───────────────────────────────────────────

@router.callback_query(F.data == "adm:weekdays")
@admin_only
async def adm_weekdays(call: CallbackQuery):
    await call.message.edit_text(
        "📆 <b>Рабочие дни</b>\n\n"
        "Нажми на день чтобы включить/выключить.\n"
        "✅ — рабочий  ❌ — выходной",
        reply_markup=await admin_weekdays_kb()
    )
    await call.answer()


@router.callback_query(F.data.startswith("adm_wd:"))
@admin_only
async def adm_toggle_weekday(call: CallbackQuery):
    weekday = int(call.data.split(":")[1])
    working = await get_working_days()
    enabled = weekday not in working
    await set_working_day(weekday, enabled)
    await call.message.edit_reply_markup(reply_markup=await admin_weekdays_kb())
    day_names = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    status = "рабочий ✅" if enabled else "выходной ❌"
    await call.answer(f"{day_names[weekday]} — {status}")


# ── Временные слоты ───────────────────────────────────────

@router.callback_query(F.data == "adm:slots")
@admin_only
async def adm_slots_menu(call: CallbackQuery):
    slots = await get_time_slots()
    slots_text = "  ".join(slots) if slots else "пусто"
    await call.message.edit_text(
        f"🕐 <b>Временные слоты</b>\n\n"
        f"Текущие: {slots_text}\n\n"
        f"Нажми ❌ на слот чтобы удалить.\n"
        f"Нажми ➕ чтобы добавить новый.",
        reply_markup=await admin_timeslots_kb()
    )
    await call.answer()


@router.callback_query(F.data.startswith("adm_rmslot:"))
@admin_only
async def adm_remove_slot(call: CallbackQuery):
    time_str = call.data.split(":", 1)[1]
    await remove_time_slot(time_str)
    slots = await get_time_slots()
    slots_text = "  ".join(slots) if slots else "пусто"
    await call.message.edit_text(
        f"🕐 <b>Временные слоты</b>\n\n"
        f"Текущие: {slots_text}\n\n"
        f"Нажми ❌ на слот чтобы удалить.\n"
        f"Нажми ➕ чтобы добавить новый.",
        reply_markup=await admin_timeslots_kb()
    )
    await call.answer(f"Слот {time_str} удалён")


@router.callback_query(F.data == "adm_addslot")
@admin_only
async def adm_add_slot_prompt(call: CallbackQuery, state: FSMContext):
    await call.message.edit_text(
        "Введите время в формате <b>ЧЧ:ММ</b>\n"
        "Например: 09:00 или 18:30"
    )
    await state.set_state(AdminStates.choosing_slot_to_block)
    await call.answer()


@router.message(AdminStates.choosing_slot_to_block)
@admin_only
async def adm_save_new_slot(message: Message, state: FSMContext):
    time_str = message.text.strip()
    # Валидация формата ЧЧ:ММ
    import re
    if not re.match(r"^\d{2}:\d{2}$", time_str):
        await message.answer("❌ Неверный формат. Введите время как 09:00 или 18:30")
        return
    await add_time_slot(time_str)
    await state.clear()
    slots = await get_time_slots()
    slots_text = "  ".join(slots) if slots else "пусто"
    await message.answer(
        f"✅ Слот {time_str} добавлен!\n\n"
        f"🕐 <b>Временные слоты</b>\n\n"
        f"Текущие: {slots_text}\n\n"
        f"Нажми ❌ на слот чтобы удалить.\n"
        f"Нажми ➕ чтобы добавить новый.",
        reply_markup=await admin_timeslots_kb()
    )


# ── Назад / noop ─────────────────────────────────────────

@router.callback_query(F.data == "adm:back")
@admin_only
async def adm_back(call: CallbackQuery):
    await call.message.edit_text("🔧 <b>Панель администратора</b>", reply_markup=admin_menu_kb())
    await call.answer()


@router.callback_query(F.data == "noop")
async def noop(call: CallbackQuery):
    await call.answer()


