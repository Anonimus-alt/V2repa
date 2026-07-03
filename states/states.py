from aiogram.fsm.state import State, StatesGroup


class BookingStates(StatesGroup):
    choosing_service = State()
    choosing_date    = State()
    choosing_time    = State()
    entering_phone   = State()
    entering_note    = State()
    confirming       = State()


class FeedbackStates(StatesGroup):
    choosing_rating = State()
    entering_text   = State()


class AdminStates(StatesGroup):
    choosing_date_to_block = State()
    choosing_slot_to_block = State()
