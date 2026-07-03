from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from datetime import date, timedelta
from niche_config import SERVICES, BOOKING_DAYS_AHEAD, MENU_BUTTONS

DAYS_RU = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
DAYS_FULL_RU = [
    "Понедельник",
    "Вторник",
    "Среда",
    "Четверг",
    "Пятница",
    "Суббота",
    "Воскресенье",
]


def main_menu_kb() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    for text in MENU_BUTTONS.values():
        builder.add(KeyboardButton(text=text))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)


def services_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for i, svc in enumerate(SERVICES):
        label = f"{svc['name']} — {svc['price']} ({svc['duration']})"
        builder.button(text=label, callback_data=f"service:{i}")
    builder.button(text="❌ Отмена", callback_data="cancel")
    builder.button(text="🏠 Главное меню", callback_data="back_to_main")
    builder.adjust(1)
    return builder.as_markup()


async def dates_kb() -> InlineKeyboardMarkup:
    from database.models import get_working_days

    working_days = await get_working_days()
    builder = InlineKeyboardBuilder()
    today = date.today()
    added = 0
    for i in range(BOOKING_DAYS_AHEAD):
        d = today + timedelta(days=i)
        if d.weekday() in working_days:
            label = f"{DAYS_RU[d.weekday()]} {d.strftime('%d.%m')}"
            builder.button(text=label, callback_data=f"date:{d.isoformat()}")
            added += 1
    if added == 0:
        builder.button(text="Нет доступных дат", callback_data="noop")
    builder.button(text="◀️ Назад", callback_data="back_to_services")
    builder.button(text="🏠 Главное меню", callback_data="back_to_main")
    builder.adjust(3)
    return builder.as_markup()


def times_kb(free_slots: list) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for t in free_slots:
        builder.button(text=t, callback_data=f"time:{t}")
    builder.button(text="◀️ Назад", callback_data="back_to_dates")
    builder.button(text="🏠 Главное меню", callback_data="back_to_main")
    builder.adjust(3)
    return builder.as_markup()


def skip_note_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🏠 Главное меню", callback_data="back_to_main")],
            [InlineKeyboardButton(text="Пропустить ➡️", callback_data="skip_note")],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_time")],
        ]
    )


def confirm_booking_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🏠 Главное меню", callback_data="back_to_main")],
            [InlineKeyboardButton(text="✅ Подтвердить", callback_data="confirm_booking")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")],
        ]
    )


def my_bookings_kb(bookings) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for b in bookings:
        label = f"❌ {b['service']} {b['date']} {b['time']}"
        builder.button(text=label, callback_data=f"cancel_booking:{b['id']}")
    builder.button(text="🏠 Главное меню", callback_data="back_to_main")
    builder.adjust(1)
    return builder.as_markup()


def rating_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for i in range(1, 6):
        builder.button(text="⭐" * i, callback_data=f"rating:{i}")
    builder.button(text="❌ Отмена", callback_data="cancel")
    builder.button(text="🏠 Главное меню", callback_data="back_to_main")
    builder.adjust(1)
    return builder.as_markup()


def skip_review_text_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🏠 Главное меню", callback_data="back_to_main")],
            [InlineKeyboardButton(text="Пропустить ➡️", callback_data="skip_review_text")],
        ]
    )


def back_to_main_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🏠 Главное меню", callback_data="back_to_main")],
        ]
    )


# ── Admin keyboards ───────────────────────────────────────


def admin_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📋 Записи на сегодня", callback_data="adm:today")],
            [InlineKeyboardButton(text="📅 Все активные записи", callback_data="adm:all")],
            [InlineKeyboardButton(text="⭐ Отзывы", callback_data="adm:reviews")],
            [InlineKeyboardButton(text="🚫 Заблокировать слот", callback_data="adm:block")],
            [InlineKeyboardButton(text="📆 Рабочие дни", callback_data="adm:weekdays")],
            [InlineKeyboardButton(text="🕐 Временные слоты", callback_data="adm:slots")],
            [InlineKeyboardButton(text="🏠 Главное меню", callback_data="back_to_main")],
        ]
    )


def admin_dates_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    today = date.today()
    for i in range(14):
        d = today + timedelta(days=i)
        label = f"{DAYS_RU[d.weekday()]} {d.strftime('%d.%m')}"
        builder.button(text=label, callback_data=f"adm_date:{d.isoformat()}")
    builder.button(text="◀️ Назад", callback_data="adm:back")
    builder.button(text="🏠 Главное меню", callback_data="back_to_main")
    builder.adjust(3)
    return builder.as_markup()


async def admin_slots_kb(date_str: str, booked: list, blocked: list) -> InlineKeyboardMarkup:
    from database.models import get_time_slots

    slots = await get_time_slots()
    builder = InlineKeyboardBuilder()
    for t in slots:
        if t in blocked:
            builder.button(text=f"🔴 {t}", callback_data=f"adm_unblock:{date_str}:{t}")
        elif t not in booked:
            builder.button(text=f"🟢 {t}", callback_data=f"adm_block:{date_str}:{t}")
        else:
            builder.button(text=f"🟡 {t}", callback_data="noop")
    builder.button(text="◀️ Назад", callback_data="adm:block")
    builder.button(text="🏠 Главное меню", callback_data="back_to_main")
    builder.adjust(3)
    return builder.as_markup()


async def admin_weekdays_kb() -> InlineKeyboardMarkup:
    from database.models import get_working_days

    working = await get_working_days()
    builder = InlineKeyboardBuilder()
    for i, name in enumerate(DAYS_FULL_RU):
        mark = "✅" if i in working else "❌"
        builder.button(text=f"{mark} {name}", callback_data=f"adm_wd:{i}")
    builder.button(text="◀️ Назад", callback_data="adm:back")
    builder.button(text="🏠 Главное меню", callback_data="back_to_main")
    builder.adjust(1)
    return builder.as_markup()


async def admin_timeslots_kb() -> InlineKeyboardMarkup:
    from database.models import get_time_slots

    slots = await get_time_slots()
    builder = InlineKeyboardBuilder()
    for t in slots:
        builder.button(text=f"❌ {t}", callback_data=f"adm_rmslot:{t}")
    builder.button(text="➕ Добавить слот", callback_data="adm_addslot")
    builder.button(text="◀️ Назад", callback_data="adm:back")
    builder.button(text="🏠 Главное меню", callback_data="back_to_main")
    builder.adjust(2)
    return builder.as_markup()
