import sqlite3
from datetime import datetime

DB_NAME = "rates.db"


def init_db() -> None:
    """Создаёт таблицу курсов, если её ещё нет."""
    try:
        with sqlite3.connect(DB_NAME) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS rates (
                    id INTEGER PRIMARY KEY,
                    currency TEXT NOT NULL,
                    rate REAL NOT NULL,
                    fetched_at TEXT NOT NULL
                )
                """
            )
    except sqlite3.Error as e:
        print(f"Ошибка инициализации БД: {e}")


def save_rate(id: int, target_currency: str, rate: float) -> None:
    """Сохраняет курс или обновляет существующую запись с тем же id."""
    date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with sqlite3.connect(DB_NAME) as conn:
            conn.execute(
                """
                INSERT INTO rates (id, currency, rate, fetched_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    currency = excluded.currency,
                    rate = excluded.rate,
                    fetched_at = excluded.fetched_at
                """,
                (id, target_currency, rate, date_str),
            )
    except sqlite3.Error as e:
        print(f"Ошибка сохранения курса: {e}")


def get_saved_rate(target_currency: str) -> float:
    """Возвращает сохранённый курс валюты или 0.0, если его нет."""
    try:
        with sqlite3.connect(DB_NAME) as conn:
            row = conn.execute(
                "SELECT rate FROM rates WHERE currency = ?", (target_currency,)
            ).fetchone()
            return float(row[0]) if row else 0.0
    except sqlite3.Error as e:
        print(f"Ошибка чтения курса: {e}")
        return 0.0
