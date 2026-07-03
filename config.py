import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
ADMIN_ID: int = int(os.getenv("ADMIN_ID", "0"))

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не задан в .env")

# ADMIN_ID опционален: бот не упадёт, если забыл добавить
if not ADMIN_ID:
    print("Предупреждение: ADMIN_ID не задан — уведомления админу отключены.")
