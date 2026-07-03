import aiosqlite
from datetime import datetime

DB_PATH = "bot.db"


async def create_tables():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                username    TEXT,
                full_name   TEXT,
                phone       TEXT,
                service     TEXT NOT NULL,
                date        TEXT NOT NULL,
                time        TEXT NOT NULL,
                note        TEXT,
                status      TEXT NOT NULL DEFAULT 'active',
                created_at  TEXT NOT NULL DEFAULT (datetime('now','localtime'))
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS reviews (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                username    TEXT,
                full_name   TEXT,
                rating      INTEGER NOT NULL,
                text        TEXT,
                created_at  TEXT NOT NULL DEFAULT (datetime('now','localtime'))
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS blocked_slots (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                date    TEXT NOT NULL,
                time    TEXT NOT NULL,
                UNIQUE(date, time)
            )
        """)
        # Таблица расписания: рабочие дни недели (0=Пн..6=Вс)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS schedule_days (
                weekday INTEGER PRIMARY KEY
            )
        """)
        # Таблица временных слотов
        await db.execute("""
            CREATE TABLE IF NOT EXISTS schedule_slots (
                time TEXT PRIMARY KEY
            )
        """)
        await db.commit()


# ── Bookings ──────────────────────────────────────────────

async def add_booking(user_id, username, full_name, phone, service, date, time, note):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "INSERT INTO bookings (user_id,username,full_name,phone,service,date,time,note) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (user_id, username, full_name, phone, service, date, time, note)
        )
        await db.commit()
        return cur.lastrowid


async def get_user_bookings(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM bookings WHERE user_id=? AND status='active' ORDER BY date,time",
            (user_id,)
        )
        return await cur.fetchall()


async def get_bookings_for_date(date: str):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM bookings WHERE date=? AND status='active' ORDER BY time",
            (date,)
        )
        return await cur.fetchall()


async def get_all_active_bookings():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM bookings WHERE status='active' ORDER BY date,time"
        )
        return await cur.fetchall()


async def cancel_booking(booking_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE bookings SET status='canceled' WHERE id=?", (booking_id,)
        )
        await db.commit()


async def get_booking_by_id(booking_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM bookings WHERE id=?", (booking_id,))
        return await cur.fetchone()


async def get_booked_times(date: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT time FROM bookings WHERE date=? AND status='active'", (date,)
        )
        rows = await cur.fetchall()
        return [r[0] for r in rows]


# ── Blocked slots ─────────────────────────────────────────

async def block_slot(date: str, time: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO blocked_slots (date,time) VALUES (?,?)", (date, time)
        )
        await db.commit()


async def unblock_slot(date: str, time: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "DELETE FROM blocked_slots WHERE date=? AND time=?", (date, time)
        )
        await db.commit()


async def get_blocked_times(date: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT time FROM blocked_slots WHERE date=?", (date,)
        )
        rows = await cur.fetchall()
        return [r[0] for r in rows]


async def get_free_slots(date: str, all_slots: list) -> list:
    booked = await get_booked_times(date)
    blocked = await get_blocked_times(date)
    taken = set(booked) | set(blocked)
    return [s for s in all_slots if s not in taken]


# ── Schedule (рабочие дни и слоты) ───────────────────────

async def get_working_days() -> list[int]:
    """Возвращает список рабочих дней из БД, или дефолт из niche_config."""
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT weekday FROM schedule_days ORDER BY weekday")
        rows = await cur.fetchall()
    if rows:
        return [r[0] for r in rows]
    from niche_config import WORKING_DAYS
    return WORKING_DAYS


async def set_working_day(weekday: int, enabled: bool):
    async with aiosqlite.connect(DB_PATH) as db:
        if enabled:
            await db.execute(
                "INSERT OR IGNORE INTO schedule_days (weekday) VALUES (?)", (weekday,)
            )
        else:
            await db.execute(
                "DELETE FROM schedule_days WHERE weekday=?", (weekday,)
            )
        await db.commit()


async def get_time_slots() -> list[str]:
    """Возвращает слоты из БД, или дефолт из niche_config."""
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT time FROM schedule_slots ORDER BY time")
        rows = await cur.fetchall()
    if rows:
        return [r[0] for r in rows]
    from niche_config import TIME_SLOTS
    return TIME_SLOTS


async def add_time_slot(time: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO schedule_slots (time) VALUES (?)", (time,)
        )
        await db.commit()


async def remove_time_slot(time: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM schedule_slots WHERE time=?", (time,))
        await db.commit()


# ── Reviews ───────────────────────────────────────────────

async def add_review(user_id, username, full_name, rating, text):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO reviews (user_id,username,full_name,rating,text) VALUES (?,?,?,?,?)",
            (user_id, username, full_name, rating, text)
        )
        await db.commit()


async def get_all_reviews():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM reviews ORDER BY created_at DESC LIMIT 50"
        )
        return await cur.fetchall()


async def seed_defaults():
    """Заполняет БД дефолтным расписанием из niche_config, если таблицы пустые."""
    from niche_config import WORKING_DAYS, TIME_SLOTS
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT COUNT(*) FROM schedule_days")
        row = await cur.fetchone()
        if row and row[0] == 0:
            for wd in WORKING_DAYS:
                await db.execute("INSERT OR IGNORE INTO schedule_days (weekday) VALUES (?)", (wd,))
        cur = await db.execute("SELECT COUNT(*) FROM schedule_slots")
        row = await cur.fetchone()
        if row and row[0] == 0:
            for t in TIME_SLOTS:
                await db.execute("INSERT OR IGNORE INTO schedule_slots (time) VALUES (?)", (t,))
        await db.commit()


        

