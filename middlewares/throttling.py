from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message
import time


class ThrottlingMiddleware(BaseMiddleware):
    """Простая защита от спама: не более 1 сообщения в секунду."""

    def __init__(self, rate: float = 1.0):
        self.rate = rate
        self._users: Dict[int, float] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        if isinstance(event, Message):
            uid = event.from_user.id
            now = time.time()
            last = self._users.get(uid, 0)
            if now - last < self.rate:
                await event.answer("⏳ Не так быстро, подождите секунду.")
                return
            self._users[uid] = now
        return await handler(event, data)
