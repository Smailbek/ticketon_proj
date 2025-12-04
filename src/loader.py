# src/loader.py

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "output.db"
CLEAN_CSV_PATH = DATA_DIR / "clean_events.csv"


def create_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """
    Создаёт (или открывает) SQLite-базу и возвращает connection.
    """
    DATA_DIR.mkdir(exist_ok=True, parents=True)
    conn = sqlite3.connect(db_path)
    return conn


def create_table(conn: sqlite3.Connection, table_name: str = "ticketon_events") -> None:
    """
    Создаём таблицу ticketon_events вручную.
    """
    create_sql = f"""
    CREATE TABLE IF NOT EXISTS {table_name} (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id TEXT,
        title TEXT,
        category TEXT,
        city TEXT,
        venue TEXT,
        event_date_raw TEXT,
        event_time_raw TEXT,
        event_date TEXT,
        event_time TEXT,
        min_price_raw TEXT,
        min_price_clean INTEGER,
        age_limit TEXT,
        url TEXT
    );
    """
    cur = conn.cursor()
    cur.execute(create_sql)
    conn.commit()


def load_clean_data_to_db(
    csv_path: Path = CLEAN_CSV_PATH,
    db_path: Path = DB_PATH,
    table_name: str = "ticketon_events",
) -> None:
    """
    Загружает clean_events.csv в SQLite таблицу ticketon_events.

    Логика:
    - читаем очищенные данные
    - приводим столбцы к нужному порядку и типам
    - очищаем таблицу (DELETE)
    - вставляем свежие данные (snapshot)
    """
    print(f"[LOADER] Reading cleaned data from {csv_path}")
    df = pd.read_csv(csv_path)

    if df.empty:
        print("[LOADER] No data to load. Exiting without writing to DB.")
        return

    # приведение min_price_clean к числу (если колонка есть)
    if "min_price_clean" in df.columns:
        df["min_price_clean"] = pd.to_numeric(df["min_price_clean"], errors="coerce")

    # приводим порядок колонок к схеме таблицы
    expected_columns = [
        "event_id",
        "title",
        "category",
        "city",
        "venue",
        "event_date_raw",
        "event_time_raw",
        "event_date",
        "event_time",
        "min_price_raw",
        "min_price_clean",
        "age_limit",
        "url",
    ]

    # оставляем только нужные колонки (если какие-то лишние появились)
    missing_cols = [c for c in expected_columns if c not in df.columns]
    if missing_cols:
        print(f"[LOADER] WARNING: Missing columns in cleaned data: {missing_cols}")

    df = df.reindex(columns=expected_columns)

    print(f"[LOADER] Rows to load: {len(df)}")

    conn = create_connection(db_path)
    create_table(conn, table_name=table_name)

    cur = conn.cursor()
    # очищаем таблицу, чтобы каждый запуск давал свежий срез данных
    print(f"[LOADER] Clearing table '{table_name}' before insert")
    cur.execute(f"DELETE FROM {table_name}")
    conn.commit()

    print(f"[LOADER] Writing data to table '{table_name}' in {db_path}")
    df.to_sql(table_name, conn, if_exists="append", index=False)

    conn.close()
    print("[LOADER] Done.")


if __name__ == "__main__":
    load_clean_data_to_db()