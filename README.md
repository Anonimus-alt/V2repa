# 🤖 Telegram Bot Template

Универсальный шаблон бота для записи клиентов и сбора отзывов.

## ✅ Функции

- Запись на услугу с выбором даты, времени и примечания
- Клиент может отменить свою запись
- Сбор отзывов со звёздами и текстом
- Уведомление администратора о каждой записи и отзыве
- Админ-панель: просмотр записей, отмена записей, блокировка слотов
- Защита от спама (throttling)
- Готов к деплою на Railway / Render

---

## 🚀 Быстрый старт

### 1. Клонировать

```bash
git clone https://github.com/you/your-bot.git
cd your-bot
```

### 2. Установить зависимости

```bash
pip install -r requirements.txt
```

### 3. Настроить .env

```bash
cp .env.example .env
```

Открыть `.env` и заполнить:
```
BOT_TOKEN=токен_от_BotFather
ADMIN_ID=твой_telegram_id
```

Токен — у [@BotFather](https://t.me/BotFather)  
ID — у [@userinfobot](https://t.me/userinfobot)

### 4. Запустить

```bash
python main.py
```

---

## 🎨 Адаптация под нишу (только 1 файл!)

Открой `niche_config.py` — там всё что нужно менять под клиента:

### Название и описание
```python
BUSINESS_NAME = "Барбершоп Black"
BUSINESS_DESCRIPTION = "Стрижки и уход за бородой в центре города."
WELCOME_EMOJI = "✂️"
```

### Услуги (с фото!)
```python
SERVICES = [
    {
        "name": "Мужская стрижка",
        "price": "1500 ₽",
        "duration": "45 мин",
        "photo_url": "https://example.com/haircut.jpg"  # или None
    },
    ...
]
```

### Расписание
```python
WORKING_DAYS = [0, 1, 2, 3, 4, 5]  # 0=Пн, 6=Вс
TIME_SLOTS = ["10:00", "11:00", "12:00", "14:00", "15:00", "16:00", "17:00"]
BOOKING_DAYS_AHEAD = 14  # На сколько дней вперёд показывать
```

### Тексты
```python
TEXTS = {
    "booking_success": "✅ Отлично! Ждём вас в барбершопе 🔥",
    ...
}
```

---

## ⚙️ Команды администратора

Написать боту `/admin` в Telegram.

| Функция | Описание |
|---|---|
| Записи на сегодня | Все записи на текущую дату |
| Все активные записи | Полный список + кнопка отмены |
| Отзывы | Последние 50 отзывов |
| Заблокировать слот | Управление расписанием (🟢/🔴) |

---

## ☁️ Деплой на Railway (с PostgreSQL)

### Шаг 1 — База данных
1. Зайди на [railway.app](https://railway.app) → New Project
2. Нажми **Add Service** → **Database** → **PostgreSQL**
3. После создания открой базу → вкладка **Connect** → скопируй **DATABASE_URL**

### Шаг 2 — Бот
1. В том же проекте → **Add Service** → **GitHub Repo** → выбери репозиторий
2. В настройках сервиса → вкладка **Variables** → добавь:
   - `BOT_TOKEN` = токен бота
   - `ADMIN_ID` = твой Telegram ID
   - `DATABASE_URL` = строка подключения из шага 1
3. Deploy → готово, база создастся автоматически!

> ✅ PostgreSQL на Railway сохраняет данные постоянно, даже при перезапусках.

---

## 📁 Структура проекта

```
niche_config.py     ← ВСЕ настройки ниши (единственный файл для изменений)
config.py           ← токен и ID из .env
main.py             ← запуск бота
handlers/
  start.py          ← приветствие, главное меню
  booking.py        ← запись (FSM)
  feedback.py       ← отзывы (FSM)
  admin.py          ← панель администратора
keyboards/
  keyboards.py      ← все клавиатуры
states/
  states.py         ← состояния FSM
middlewares/
  throttling.py     ← защита от спама
database/
  models.py         ← работа с БД (SQLite)
```
