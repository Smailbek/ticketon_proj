# src/cleaner.py

from __future__ import annotations

import pandas as pd
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
RAW_PATH = DATA_DIR / "raw_events.csv"
CLEAN_PATH = DATA_DIR / "clean_events.csv"


def clean_ticketon_data(
    raw_path: Path = RAW_PATH,
    output_path: Path = CLEAN_PATH,
) -> str:
    print(f"[CLEANER] Reading raw data from {raw_path}")

    df = pd.read_csv(raw_path)

    # 1) удалить строки без URL
    before = len(df)
    df = df.dropna(subset=["url"])
    print(f"[CLEANER] Dropped rows without url: {before - len(df)}")

    # 2) удалить дубликаты URL
    before = len(df)
    df = df.drop_duplicates(subset=["url"])
    print(f"[CLEANER] Dropped duplicate urls: {before - len(df)}")

    # 3) очистка текстовых колонок
    text_cols = [
        "title",
        "category",
        "venue",
        "event_date_raw",
        "event_time_raw",
        "min_price_raw",
        "age_limit",
        "city",
    ]

    for col in text_cols:
        if col in df.columns:
            df[col] = df[col].astype("string").str.strip()

    # 4) Устанавливаем город
    df.loc[df["url"].str.contains("/almaty/", na=False), "city"] = "Алматы"
    df.loc[df["url"].str.contains("/astana/", na=False), "city"] = "Астана"
    df.loc[df["url"].str.contains("/shymkent/", na=False), "city"] = "Шымкент"

    # 5) Парсим дату и время
    def split_date_time(raw: str | None):
        if not isinstance(raw, str) or "," not in raw:
            return None, None
        date_part, time_part = raw.split(",", 1)
        return date_part.strip(), time_part.strip()

    df["event_date"], df["event_time"] = zip(
        *df["event_date_raw"].map(split_date_time)
    )

    # 6) Очищаем цены: убираем "от " и пробелы
    if "min_price_raw" in df.columns:
        df["min_price_clean"] = (
            df["min_price_raw"]
            .astype("string")
            .str.replace("от", "", regex=False)
            .str.replace(" ", "", regex=False)
            .str.extract(r"(\d+)")
        )

    # 7) Сохраняем результат
    df.to_csv(output_path, index=False, encoding="utf-8-sig")
    print(f"[CLEANER] Saved cleaned data to {output_path}")

    return str(output_path)


if __name__ == "__main__":
    clean_ticketon_data()
