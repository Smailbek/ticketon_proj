from __future__ import annotations

import csv
import time
from pathlib import Path
from typing import Dict, List, Optional

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True, parents=True)


# -------------------------------------
# Driver init
# -------------------------------------
def _init_driver(headless: bool = True) -> webdriver.Chrome:
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-dev-shm-usage")

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    return driver


# -------------------------------------
# FORCE NAVIGATION (fixes redirect bug)
# -------------------------------------
def _force_city_navigation(driver: webdriver.Chrome, city_slug: str):
    print(f"\n[NAV] Switching to city → {city_slug}")

    # очищаем cookies и storage, чтобы Ticketon не возвращал в Алматы
    driver.delete_all_cookies()
    try:
        driver.execute_script("window.localStorage.clear();")
        driver.execute_script("window.sessionStorage.clear();")
    except Exception:
        pass

    target = f"https://ticketon.kz/{city_slug}"
    driver.execute_script(f"window.location.href='{target}';")
    time.sleep(2)

    print(f"[NAV] Current URL: {driver.current_url}")
    return driver.current_url


# -------------------------------------
# Close popup if appears
# -------------------------------------
def _close_popup_if_exists(driver: webdriver.Chrome) -> None:
    try:
        close_btn = WebDriverWait(driver, 3).until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "button.Modal_modalCloseBtn__yJk9G")
            )
        )
        close_btn.click()
        print("[POPUP] Closed popup.")
    except Exception:
        pass


# -------------------------------------
# Infinite scroll
# -------------------------------------
def _scroll_to_load_all_events(
    driver: webdriver.Chrome,
    card_selector: str,
    max_rounds: int = 25,
    pause: float = 2.0,
) -> None:
    last = 0
    for i in range(max_rounds):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(pause)

        cards = driver.find_elements(By.CSS_SELECTOR, card_selector)
        count = len(cards)
        print(f"[SCROLL] Round {i+1}: {count} cards")

        if count == last:
            print("[SCROLL] No new cards → stop.")
            break

        last = count


# -------------------------------------
# Extract data from card
# -------------------------------------
def _extract_card_data(card) -> Dict[str, Optional[str]]:
    def safe(sel: str) -> Optional[str]:
        try:
            return card.find_element(By.CSS_SELECTOR, sel).text.strip()
        except Exception:
            return None

    def safe_list(sel: str) -> List[str]:
        try:
            return [e.text.strip() for e in card.find_elements(By.CSS_SELECTOR, sel)]
        except Exception:
            return []

    def safe_attr(sel: str, attr: str) -> Optional[str]:
        try:
            return card.find_element(By.CSS_SELECTOR, sel).get_attribute(attr)
        except Exception:
            return None

    # Заголовки
    title = safe(".DetailedCardInfo_eventTitle__7VjTp")              # Deep Purple в Алматы
    hover_title = safe(".DetailedCardHover_eventHoverTitle__OpJPs")  # MEGADETH (hover)
    category = safe(".DetailedCardHover_eventType__NfTCo")           # Концерты / Театр / ...

    # Инфостроки: дата+время, площадка, цена
    info_rows = safe_list(".DetailedCardInfoItem_eventInfoText__P5XSL")
    # пример: ["ср 22 апр, 20:00", "Almaty Arena 2", "от 37000"]

    event_date_raw = info_rows[0] if len(info_rows) > 0 else None
    venue = info_rows[1] if len(info_rows) > 1 else None
    min_price_raw = info_rows[2] if len(info_rows) > 2 else None

    # Время вытаскиваем из строки "ср 22 апр, 20:00" → "20:00"
    event_time_raw = None
    if event_date_raw and "," in event_date_raw:
        event_time_raw = event_date_raw.split(",")[-1].strip()

    # Картинка и текст кнопки
    img_url = safe_attr("img[alt='event-poster']", "src")
    button_text = safe(".DetailedCardHover_eventButton__tamEb")      # "Купить билет"

    # URL события
    url = None
    try:
        link_el = card.find_element(
            By.CSS_SELECTOR, "a.DetailedCardWrapper_eventItem__ZS8dA"
        )
        url = link_el.get_attribute("href")
    except Exception:
        url = None

    # event_id из url: /event/megadeth-almaty → megadeth
    event_id = None
    if url and "/event/" in url:
        try:
            event_id = url.split("/event/")[1].split("?")[0].split("-")[0]
        except Exception:
            pass

    return {
        "event_id": event_id,
        "title": title,
        "hover_title": hover_title,
        "category": category,
        "venue": venue,
        "event_date_raw": event_date_raw,
        "event_time_raw": event_time_raw,
        "min_price_raw": min_price_raw,
        "img_url": img_url,
        "button_text": button_text,
        "age_limit": None,   # если появится отдельным элементом — можно будет допарсить
        "city": None,        # проставляем дальше в цикле по городам
        "url": url,
    }


# -------------------------------------
# MAIN SCRAPER
# -------------------------------------
def scrape_ticketon(output_path: Path | None = None, headless: bool = True) -> str:
    if output_path is None:
        output_path = DATA_DIR / "raw_events.csv"

    # 4 города
    cities = ["almaty", "astana", "shymkent", "aktobe"]

    city_names = {
        "almaty": "Алматы",
        "astana": "Астана",
        "shymkent": "Шымкент",
        "aktobe": "Актобе",
    }

    # Берём именно слайд-карточку
    CARD_SELECTOR = "div.DetailedCardsSlider_detailedCardSlide__3Q4IN"

    driver = _init_driver(headless)
    all_rows: List[Dict[str, Optional[str]]] = []

    try:
        for city in cities:
            print(f"\n===== CITY: {city} =====")
            _force_city_navigation(driver, city)
            _close_popup_if_exists(driver)

            # Ждём появления хотя бы одной карточки
            WebDriverWait(driver, 20).until(
                EC.presence_of_all_elements_located((By.CSS_SELECTOR, CARD_SELECTOR))
            )

            print(f"[INFO] Cards detected for {city}. Scrolling…")
            _scroll_to_load_all_events(driver, CARD_SELECTOR)

            cards = driver.find_elements(By.CSS_SELECTOR, CARD_SELECTOR)
            print(f"[INFO] {city}: total cards = {len(cards)}")

            for idx, card in enumerate(cards, start=1):
                # КРИТИЧЕСКОЕ МЕСТО: скроллим к карточке,
                # чтобы DetailedCardInfo_eventInfo__ApEXx дорисовался
                driver.execute_script(
                    "arguments[0].scrollIntoView({block: 'center'});",
                    card,
                )
                time.sleep(0.8)

                data = _extract_card_data(card)
                data["city"] = city_names.get(city, city)

                print(f"[DEBUG] {city} card #{idx}: {data}")

                # считаем валидной записью, если есть title или url
                if data.get("title") or data.get("url"):
                    all_rows.append(data)

        print(f"\n[TOTAL] Total events collected: {len(all_rows)}")

        # Чётко фиксируем порядок колонок, как ты прислал
        fieldnames = [
            "event_id",
            "title",
            "hover_title",
            "category",
            "venue",
            "event_date_raw",
            "event_time_raw",
            "min_price_raw",
            "img_url",
            "button_text",
            "age_limit",
            "city",
            "url",
        ]

        with open(output_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for row in all_rows:
                writer.writerow(row)

        print(f"[DONE] Saved to {output_path}")
        return str(output_path)

    finally:
        driver.quit()


if __name__ == "__main__":
    scrape_ticketon(headless=False)
