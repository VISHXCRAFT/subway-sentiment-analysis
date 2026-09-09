import duckdb
import hashlib
import os
import time
import random
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException, NoSuchElementException, WebDriverException
)
from webdriver_manager.chrome import ChromeDriverManager
from langdetect import detect, LangDetectException

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'subway_de.duckdb')

SCROLL_PAUSE       = 2.5
STORE_PAUSE_MIN    = 8
STORE_PAUSE_MAX    = 15
ERROR_SLEEP        = 60
PAGE_LOAD_TIMEOUT  = 25
MAX_STALE_SCROLLS  = 3      # stop after this many scrolls with no new reviews
REVIEW_LABELS      = ["reviews", "rezensionen"]

def make_review_id(store_id, reviewer_name, review_text):
    raw = f"{store_id}|{reviewer_name}|{review_text[:50]}"
    return hashlib.md5(raw.encode()).hexdigest()[:16]

def detect_language(text):
    try:
        return detect(text)
    except LangDetectException:
        return "unknown"

def parse_rating(element):
    try:
        label = element.get_attribute("aria-label") or ""
        return int(label.strip().split(" ")[0])
    except Exception:
        return None

def force_english_url(url):
    if "hl=" in url:
        return url
    return url + ("&hl=en" if "?" in url else "?hl=en")

def get_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--window-size=1280,900")
    options.add_argument("--window-position=2000,0")  # off-screen, still active
    options.add_argument("--lang=en-US")
    options.add_argument("--disable-notifications")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-dev-shm-usage")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )
    driver.execute_script(
        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    )
    return driver

def dismiss_consent_banner(driver):
    """Auto-accept Google cookie/consent banner if present."""
    consent_selectors = [
        "button[aria-label='Accept all']",
        "button[aria-label='Alle akzeptieren']",
        "button[aria-label='Akzeptieren']",
        "form[action*='consent'] button",
        "button.tHlp8d",
    ]
    time.sleep(2)
    for selector in consent_selectors:
        try:
            btn = driver.find_element(By.CSS_SELECTOR, selector)
            driver.execute_script("arguments[0].click();", btn)
            print("  [Consent] Banner dismissed")
            time.sleep(1.5)
            return
        except NoSuchElementException:
            continue

def click_reviews_tab(driver, wait):
    try:
        tabs = wait.until(EC.presence_of_all_elements_located(
            (By.CSS_SELECTOR, "button[role='tab']")
        ))
        for tab in tabs:
            label = (tab.get_attribute("aria-label") or "").lower()
            if any(r in label for r in REVIEW_LABELS):
                driver.execute_script("arguments[0].click();", tab)
                time.sleep(2)
                return True
    except TimeoutException:
        pass
    print("  [Warning] Reviews tab not found")
    return False

def get_scrollable_panel(driver):
    """Find the reviews scrollable panel using multiple selector fallbacks."""
    selectors = [
        "div.m6QErb.DxyBCb.kA9KIf",
        "div.m6QErb.DxyBCb",
        "div.m6QErb[tabindex='-1']",
    ]
    for selector in selectors:
        try:
            panels = driver.find_elements(By.CSS_SELECTOR, selector)
            if panels:
                return panels[-1]
        except Exception:
            continue
    return None

def expand_more_buttons(driver):
    """Click all 'More' buttons to expand truncated review text."""
    try:
        btns = driver.find_elements(By.CSS_SELECTOR, "button.w8nwRe")
        for btn in btns:
            try:
                driver.execute_script("arguments[0].click();", btn)
                time.sleep(0.2)
            except Exception:
                pass
    except Exception:
        pass

def scroll_until_exhausted(driver, scrollable):
    """
    Scroll until no new reviews load.
    Uses stale scroll counter instead of fixed MAX_SCROLLS
    so stores with 800+ reviews get fully scraped.
    """
    last_count   = 0
    stale_count  = 0
    scroll_num   = 0

    while stale_count < MAX_STALE_SCROLLS:
        if scrollable:
            driver.execute_script(
                "arguments[0].scrollTop = arguments[0].scrollHeight",
                scrollable
            )
        else:
            driver.execute_script(
                "window.scrollTo(0, document.body.scrollHeight)"
            )
        time.sleep(SCROLL_PAUSE)
        expand_more_buttons(driver)

        cards = driver.find_elements(By.CSS_SELECTOR, "div.jftiEf")
        current_count = len(cards)
        scroll_num += 1

        print(f"    Scroll {scroll_num} — reviews visible: {current_count}")

        if current_count > last_count:
            last_count  = current_count
            stale_count = 0
        else:
            stale_count += 1

    print(f"    Scroll complete — {last_count} reviews loaded")
    return last_count

def extract_reviews(driver, con, store_id):
    cards = driver.find_elements(By.CSS_SELECTOR, "div.jftiEf")
    saved = 0

    for card in cards:
        try:
            # Expand "More" button per card individually
            try:
                more_btn = card.find_element(By.CSS_SELECTOR, "button.w8nwRe")
                driver.execute_script("arguments[0].click();", more_btn)
                time.sleep(0.5)
            except NoSuchElementException:
                pass

            try:
                reviewer_name = card.find_element(
                    By.CSS_SELECTOR, "div.d4r55"
                ).text.strip()
            except NoSuchElementException:
                reviewer_name = "Anonymous"

            rating = None
            try:
                rating_el = card.find_element(By.CSS_SELECTOR, "span.kvMYJc")
                rating = parse_rating(rating_el)
            except NoSuchElementException:
                pass

            review_text = None
            try:
                text = card.find_element(
                    By.CSS_SELECTOR, "span.wiI7pd"
                ).text.strip()
                review_text = text if text else None
            except NoSuchElementException:
                pass

            review_date = None
            try:
                date = card.find_element(
                    By.CSS_SELECTOR, "span.rsqaWe"
                ).text.strip()
                review_date = date if date else None
            except NoSuchElementException:
                pass

            # Only detect language if there is actual text
            language = None
            if review_text:
                language = detect_language(review_text)

            review_id = make_review_id(store_id, reviewer_name, review_text or "")

            exists = con.execute(
                "SELECT COUNT(1) FROM reviews WHERE review_id = ?", [review_id]
            ).fetchone()[0]
            if exists:
                continue

            con.execute("""
                INSERT INTO reviews
                (review_id, store_id, reviewer_name, rating,
                 review_text, review_date, language)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, [review_id, store_id, reviewer_name,
                  rating, review_text, review_date, language])
            saved += 1

        except Exception as e:
            print(f"    [Warning] Skipped card: {e}")
            continue

    con.commit()
    return saved

def scrape_store(driver, store, con):
    store_id   = store["store_id"]
    maps_url   = force_english_url(store["maps_cid_url"])
    started_at = datetime.now()
    reviews_scraped = 0

    print(f"  URL: {maps_url}")

    try:
        driver.get(maps_url)
        dismiss_consent_banner(driver)

        wait = WebDriverWait(driver, PAGE_LOAD_TIMEOUT)

        # Wait for tabs
        try:
            wait.until(EC.presence_of_element_located(
                (By.CSS_SELECTOR, "button[role='tab']")
            ))
        except TimeoutException:
            print("  [Skip] Page did not load tabs — possible block")
            con.execute("""
                INSERT INTO scrape_log
                (store_id, status, reviews_scraped, error_message,
                 attempted_at, started_at, finished_at, duration_seconds)
                VALUES (?, 'error', 0, 'Tabs did not load',
                 current_timestamp, ?, ?, ?)
            """, [store_id, started_at, datetime.now(),
                  round((datetime.now()-started_at).total_seconds(), 1)])
            con.commit()
            time.sleep(ERROR_SLEEP)
            return 0

        time.sleep(2)

        # Click reviews tab
        if not click_reviews_tab(driver, wait):
            con.execute("""
                INSERT INTO scrape_log
                (store_id, status, reviews_scraped, error_message,
                 attempted_at, started_at, finished_at, duration_seconds)
                VALUES (?, 'no_reviews_tab', 0, 'Reviews tab not found',
                 current_timestamp, ?, ?, ?)
            """, [store_id, started_at, datetime.now(),
                  round((datetime.now()-started_at).total_seconds(), 1)])
            con.commit()
            return 0

        # Wait for first review cards
        try:
            wait.until(EC.presence_of_element_located(
                (By.CSS_SELECTOR, "div.jftiEf")
            ))
        except TimeoutException:
            print("  [Skip] No review cards loaded")
            con.execute("""
                INSERT INTO scrape_log
                (store_id, status, reviews_scraped, error_message,
                 attempted_at, started_at, finished_at, duration_seconds)
                VALUES (?, 'no_reviews', 0, 'No review cards found',
                 current_timestamp, ?, ?, ?)
            """, [store_id, started_at, datetime.now(),
                  round((datetime.now()-started_at).total_seconds(), 1)])
            con.commit()
            return 0

        # Get scrollable panel and scroll to exhaustion
        scrollable = get_scrollable_panel(driver)
        scroll_until_exhausted(driver, scrollable)

        # Extract and save all reviews
        reviews_scraped = extract_reviews(driver, con, store_id)
        finished_at = datetime.now()
        duration = round((finished_at - started_at).total_seconds(), 1)
        print(f"  Saved {reviews_scraped} new reviews in {duration}s")

        con.execute("""
            INSERT INTO scrape_log
            (store_id, status, reviews_scraped, error_message,
             attempted_at, started_at, finished_at, duration_seconds)
            VALUES (?, 'success', ?, null,
             current_timestamp, ?, ?, ?)
        """, [store_id, reviews_scraped, started_at, finished_at, duration])
        con.commit()
        return reviews_scraped

    except WebDriverException as e:
        msg = str(e)[:300]
        print(f"  [WebDriver Error] {msg}")
        con.execute("""
            INSERT INTO scrape_log
            (store_id, status, reviews_scraped, error_message,
             attempted_at, started_at, finished_at, duration_seconds)
            VALUES (?, 'error', ?, ?,
             current_timestamp, ?, ?, ?)
        """, [store_id, reviews_scraped, msg, started_at, datetime.now(),
              round((datetime.now()-started_at).total_seconds(), 1)])
        con.commit()
        time.sleep(ERROR_SLEEP)
        return reviews_scraped

    except Exception as e:
        msg = str(e)[:300]
        print(f"  [Error] {msg}")
        con.execute("""
            INSERT INTO scrape_log
            (store_id, status, reviews_scraped, error_message,
             attempted_at, started_at, finished_at, duration_seconds)
            VALUES (?, 'error', ?, ?,
             current_timestamp, ?, ?, ?)
        """, [store_id, reviews_scraped, msg, started_at, datetime.now(),
              round((datetime.now()-started_at).total_seconds(), 1)])
        con.commit()
        return reviews_scraped

def run_ingestion():
    con = duckdb.connect(DB_PATH)

    # Get all stores not yet successfully scraped
    stores = con.execute("""
        SELECT store_id, name, city, state, maps_cid_url
        FROM stores
        WHERE maps_cid_url != ''
        AND store_id NOT IN (
            SELECT store_id FROM scrape_log WHERE status = 'success'
        )
        ORDER BY state, city
    """).fetchall()

    stores = [
        {"store_id": r[0], "name": r[1],
         "city": r[2], "state": r[3], "maps_cid_url": r[4]}
        for r in stores
    ]

    total_stores  = len(stores)
    total_reviews = 0
    session_start = datetime.now()

    print("=" * 60)
    print(f"Review ingestion starting")
    print(f"Stores to scrape: {total_stores}")
    print(f"Session start:    {session_start.strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    driver = get_driver()

    try:
        for i, store in enumerate(stores, 1):
            print(f"\n[{i}/{total_stores}] {store['state']} | "
                  f"{store['city']} | {store['name']}")

            count = scrape_store(driver, store, con)
            total_reviews += count

            if i < total_stores:
                sleep_time = random.uniform(STORE_PAUSE_MIN, STORE_PAUSE_MAX)
                print(f"  Sleeping {sleep_time:.1f}s...")
                time.sleep(sleep_time)

    except KeyboardInterrupt:
        print("\n\nStopped by user — progress saved to DuckDB")

    finally:
        driver.quit()
        con.close()

        session_end = datetime.now()
        duration    = session_end - session_start
        h, rem      = divmod(int(duration.total_seconds()), 3600)
        m, s        = divmod(rem, 60)

        print("\n" + "=" * 60)
        print(f"Session ended:    {session_end.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Total runtime:    {h}h {m}m {s}s")
        print(f"Stores processed: {total_stores}")
        print(f"Reviews scraped:  {total_reviews}")
        print("=" * 60)

if __name__ == "__main__":
    run_ingestion()