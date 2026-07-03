from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from niche_config import TEXTS, MENU_BUTTONS
from keyboards.keyboards import rating_kb, skip_review_text_kb, main_menu_kb, back_to_main_kb
from states.states import FeedbackStates
from database.models import add_review
from config import ADMIN_ID

router = Router()


@router.message(lambda m: m.text == MENU_BUTTONS["feedback"])
async def start_feedback(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(TEXTS["feedback_rate"], reply_markup=rating_kb())
    await state.set_state(FeedbackStates.choosing_rating)


@router.callback_query(FeedbackStates.choosing_rating, F.data.startswith("rating:"))
async def choose_rating(call: CallbackQuery, state: FSMContext):
    rating = int(call.data.split(":")[1])
    await state.update_data(rating=rating)
    await call.message.edit_text(TEXTS["feedback_text"], reply_markup=skip_review_text_kb())
    await state.set_state(FeedbackStates.entering_text)
    await call.answer()


@router.message(FeedbackStates.entering_text)
async def enter_review_text(message: Message, state: FSMContext):
    await _save_review(message, state, text=message.text)


@router.callback_query(FeedbackStates.entering_text, F.data == "skip_review_text")
async def skip_review_text(call: CallbackQuery, state: FSMContext):
    await _save_review(call.message, state, text=None, edit=True)
    await call.answer()


async def _save_review(target, state: FSMContext, text, edit=False):
    data = await state.get_data()
    user_id = target.chat.id if hasattr(target, "chat") else target.from_user.id

    # получаем user из state metadata (сохраняем при старте)
    state_data = await state.get_data()
    full_name = state_data.get("full_name", "")
    username = state_data.get("username", "")

    await add_review(
        user_id=user_id,
        username=username,
        full_name=full_name,
        rating=data["rating"],
        text=text,
    )

    stars = "⭐" * data["rating"]
    thanks = TEXTS["feedback_thanks"]
    if edit:
        await target.edit_text(f"{stars}\n{thanks}")
    else:
        await target.answer(f"{stars}\n{thanks}")

    await state.clear()

    # Уведомление администратору
    note = f"\n💬 {text}" if text else ""
    admin_text = f"⭐ Новый отзыв {stars}{note}"
    try:
        await target.bot.send_message(ADMIN_ID, admin_text)
    except Exception:
        pass


@router.callback_query(F.data == "back_to_main")
async def feedback_back_to_main(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.delete()
    await call.message.answer(TEXTS["main_menu"], reply_markup=main_menu_kb())
    await call.answer()
