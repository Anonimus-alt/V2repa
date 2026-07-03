from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from niche_config import SERVICES, TEXTS, MENU_BUTTONS
from keyboards.keyboards import (
    services_kb,
    dates_kb,
    times_kb,
    skip_note_kb,
    confirm_booking_kb,
    my_bookings_kb,
    main_menu_kb,
    back_to_main_kb,
)
from states.states import BookingStates
from database.models import (
    add_booking, get_user_bookings, cancel_booking,
    get_free_slots, get_booking_by_id, get_time_slots,
)
from config import ADMIN_ID
import html

router = Router()


# ── Старт записи ─────────────────────────────────────────

@router.message(lambda m: m.text == MENU_BUTTONS["book"])
async def start_booking(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(TEXTS["choose_service"], reply_markup=services_kb())
    await state.set_state(BookingStates.choosing_service)


# ── Выбор услуги ─────────────────────────────────────────

@router.callback_query(BookingStates.choosing_service, F.data.startswith("service:"))
async def choose_service(call: CallbackQuery, state: FSMContext):
    idx = int(call.data.split(":")[1])
    svc = SERVICES[idx]
    await state.update_data(service=svc["name"], service_idx=idx)

    if svc.get("photo_url"):
        await call.message.answer_photo(
            photo=svc["photo_url"],
            caption=f"<b>{svc['name']}</b>\n💰 {svc['price']} | ⏱ {svc['duration']}"
        )

    await call.message.edit_text(TEXTS["choose_date"], reply_markup=await dates_kb())
    await state.set_state(BookingStates.choosing_date)
    await call.answer()


@router.callback_query(F.data == "back_to_services")
async def back_to_services(call: CallbackQuery, state: FSMContext):
    await call.message.edit_text(TEXTS["choose_service"], reply_markup=services_kb())
    await state.set_state(BookingStates.choosing_service)
    await call.answer()


# ── Выбор даты ───────────────────────────────────────────

@router.callback_query(BookingStates.choosing_date, F.data.startswith("date:"))
async def choose_date(call: CallbackQuery, state: FSMContext):
    date_str = call.data.split(":", 1)[1]
    slots = await get_time_slots()
    free = await get_free_slots(date_str, slots)
    if not free:
        await call.answer(TEXTS["no_slots"], show_alert=True)
        return
    await state.update_data(date=date_str)
    await call.message.edit_text(TEXTS["choose_time"], reply_markup=times_kb(free))
    await state.set_state(BookingStates.choosing_time)
    await call.answer()


@router.callback_query(F.data == "back_to_dates")
async def back_to_dates(call: CallbackQuery, state: FSMContext):
    await call.message.edit_text(TEXTS["choose_date"], reply_markup=await dates_kb())
    await state.set_state(BookingStates.choosing_date)
    await call.answer()


# ── Выбор времени ─────────────────────────────────────────

@router.callback_query(BookingStates.choosing_time, F.data.startswith("time:"))
async def choose_time(call: CallbackQuery, state: FSMContext):
    time_str = call.data.split(":", 1)[1]  # "time:16:00" -> "16:00"
    await state.update_data(time=time_str)
    await call.message.edit_text(TEXTS["note_prompt"], reply_markup=skip_note_kb())
    await state.set_state(BookingStates.entering_note)
    await call.answer()


@router.callback_query(F.data == "back_to_time")
async def back_to_time(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    slots = await get_time_slots()
    free = await get_free_slots(data["date"], slots)
    await call.message.edit_text(TEXTS["choose_time"], reply_markup=times_kb(free))
    await state.set_state(BookingStates.choosing_time)
    await call.answer()


# ── Примечание ───────────────────────────────────────────

@router.message(BookingStates.entering_note)
async def enter_note(message: Message, state: FSMContext):
    await state.update_data(note=message.text)
    await _show_confirmation(message, state)


@router.callback_query(BookingStates.entering_note, F.data == "skip_note")
async def skip_note(call: CallbackQuery, state: FSMContext):
    await state.update_data(note=None)
    await _show_confirmation(call.message, state, edit=True)
    await call.answer()


async def _show_confirmation(target, state: FSMContext, edit=False):
    data = await state.get_data()
    svc = SERVICES[data["service_idx"]]
    note_raw = data.get("note") or ""
    note_line = f"\n📝 Примечание: {html.escape(note_raw)}" if note_raw else ""
    text = (
        f"{TEXTS['confirm_booking']}\n\n"
        f"💆 <b>Услуга:</b> {svc['name']}\n"
        f"💰 <b>Цена:</b> {svc['price']}\n"
        f"📅 <b>Дата:</b> {data['date']}\n"
        f"🕐 <b>Время:</b> {data['time']}"
        f"{note_line}"
    )
    if edit:
        await target.edit_text(text, reply_markup=confirm_booking_kb())
    else:
        await target.answer(text, reply_markup=confirm_booking_kb())
    await state.set_state(BookingStates.confirming)


# ── Подтверждение ─────────────────────────────────────────

@router.callback_query(BookingStates.confirming, F.data == "confirm_booking")
async def confirm_booking(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    user = call.from_user

    booking_id = await add_booking(
        user_id=user.id,
        username=user.username or "",
        full_name=user.full_name,
        phone="",
        service=data["service"],
        date=data["date"],
        time=data["time"],
        note=data.get("note"),
    )

    await call.message.edit_text(TEXTS["booking_success"])
    await state.clear()

    svc = SERVICES[data["service_idx"]]
    note_raw = data.get("note") or ""
    note_line = f"\n📝 Примечание: {html.escape(note_raw)}" if note_raw else ""

    admin_text = (
        f"📅 <b>Новая запись #{booking_id}</b>\n\n"
        f"👤 {html.escape(user.full_name or '')}"
        f"{' (@' + html.escape(user.username or '') + ')' if user.username else ''}\n"
        f"💆 {svc['name']} — {svc['price']}\n"
        f"📅 {data['date']} в {data['time']}"
        f"{note_line}"
    )
    try:
        await call.bot.send_message(ADMIN_ID, admin_text)
    except Exception:
        pass

    await call.answer()


# ── Отмена ───────────────────────────────────────────────

@router.callback_query(F.data == "cancel")
async def cancel_flow(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text("Отменено.")
    await call.answer()


# ── Вообще в главное меню ─────────────────────────────────

@router.callback_query(F.data == "back_to_main")
async def back_to_main(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.delete()
    await call.message.answer(TEXTS["main_menu"], reply_markup=main_menu_kb())
    await call.answer()


# ── Мои записи ───────────────────────────────────────────

@router.message(lambda m: m.text == MENU_BUTTONS["my_bookings"])
async def my_bookings(message: Message):
    bookings = await get_user_bookings(message.from_user.id)
    if not bookings:
        await message.answer(TEXTS["my_bookings_empty"])
        return
    text = "🗓 <b>Ваши активные записи</b>\nНажмите на запись чтобы отменить:\n"
    await message.answer(text, reply_markup=my_bookings_kb(bookings))


@router.callback_query(F.data.startswith("cancel_booking:"))
async def user_cancel_booking(call: CallbackQuery):
    booking_id = int(call.data.split(":")[1])
    b = await get_booking_by_id(booking_id)
    if not b or b["user_id"] != call.from_user.id:
        await call.answer("Запись не найдена.", show_alert=True)
        return
    await cancel_booking(booking_id)
    await call.message.edit_text(TEXTS["booking_canceled_user"])
    await call.answer()
