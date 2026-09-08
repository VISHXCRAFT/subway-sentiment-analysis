import requests
from bs4 import BeautifulSoup
import duckdb
import time
import hashlib
import os
import re

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'subway_de.duckdb')
BASE_URL = "https://restaurants.subway.com"
GERMANY_URL = f"{BASE_URL}/germany"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}

SKIP_SLUGS = {"additional-locations", "index.html", "de", "deutschland"}

def get_soup(url, retries=3, sleep_on_fail=30):
    for attempt in range(retries):
        try:
            response = requests.get(url, headers=HEADERS, timeout=15)
            if response.status_code == 200:
                return BeautifulSoup(response.text, "html.parser")
            else:
                print(f"  [HTTP {response.status_code}] {url} — waiting {sleep_on_fail}s")
                time.sleep(sleep_on_fail)
        except Exception as e:
            print(f"  [Error] {e} — attempt {attempt+1}/{retries}")
            time.sleep(sleep_on_fail)
    print(f"  [Failed] Could not fetch {url} after {retries} attempts")
    return None

def make_store_id(url):
    return hashlib.md5(url.encode()).hexdigest()[:12]

def normalize_href(href):
    """
    All hrefs on this site are root-relative but written as:
      - 'germany/bw'           (from germany page)
      - '../germany/bw/city'   (from state page)
      - '../../germany/bw/...' (from city page)
    Strip all leading ../ and prepend BASE_URL.
    """
    href = href.strip()
    # Remove all leading ../
    while href.startswith("../"):
        href = href[3:]
    if href.startswith("germany/"):
        return BASE_URL + "/" + href
    return None

def url_depth(url):
    """
    Segments after /germany/:
      germany/bw              → depth 1 (state)
      germany/bw/stuttgart    → depth 2 (city)
      germany/bw/stuttgart/x  → depth 3 (store)
    """
    path = url.replace(BASE_URL + "/germany/", "")
    segments = [p for p in path.split("/") if p]
    return len(segments)

def get_subway_links(page_url):
    soup = get_soup(page_url)
    if not soup:
        return []

    results = []
    seen = set()

    for a in soup.select("a[href]"):
        href = a.get("href", "").strip()
        if not href or href.startswith("#"):
            continue

        url = normalize_href(href)
        if not url:
            continue
        if url in seen:
            continue

        last_segment = url.rstrip("/").split("/")[-1]
        if last_segment in SKIP_SLUGS:
            continue

        seen.add(url)
        results.append({
            "url":  url,
            "name": a.get_text(strip=True)
        })

    return results

def get_state_links():
    print("Fetching German states...")
    links = get_subway_links(GERMANY_URL)

    states = []
    seen_codes = set()

    for l in links:
        if url_depth(l["url"]) == 1:
            code = l["url"].rstrip("/").split("/")[-1]
            if code in seen_codes:
                continue
            # Hamburg special case: germany/hh/hamburg → normalize to germany/hh
            # Already handled by normalize_href stripping ../
            # but Hamburg href is 'germany/hh/hamburg' which gives depth 2
            # We detect it by checking if name looks like a state
            seen_codes.add(code)
            states.append({
                "name": l["name"],
                "url":  l["url"],
                "code": code
            })

    # Hamburg comes in as depth 2 (germany/hh/hamburg) — fix it
    # Re-check links for Hamburg pattern: depth 2 but is actually a state
    for l in links:
        if url_depth(l["url"]) == 2:
            parts = l["url"].replace(BASE_URL + "/germany/", "").split("/")
            state_code = parts[0]
            city_slug  = parts[1]
            # If city slug matches state name (like hh/hamburg) it's a state entry
            if state_code not in seen_codes:
                seen_codes.add(state_code)
                states.append({
                    "name": l["name"],
                    "url":  BASE_URL + "/germany/" + state_code,
                    "code": state_code
                })

    print(f"  Found {len(states)} states:")
    for s in states:
        print(f"    {s['name']} ({s['code']}) → {s['url']}")
    return states

def get_stores_from_state(state):
    print(f"\n  Processing: {state['name']}")
    links = get_subway_links(state["url"])

    store_links = []
    city_links  = []

    for l in links:
        d = url_depth(l["url"])
        if d >= 3:
            store_links.append(l)
        elif d == 2:
            city_links.append(l)

    print(f"    Direct stores: {len(store_links)} | Cities to expand: {len(city_links)}")

    for city in city_links:
        print(f"    Expanding city: {city['name']}")
        city_stores = get_subway_links(city["url"])
        time.sleep(1)
        for s in city_stores:
            if url_depth(s["url"]) >= 3:
                store_links.append(s)

    print(f"    Total stores in {state['name']}: {len(store_links)}")
    return store_links

def extract_city(url):
    parts = url.replace(BASE_URL + "/germany/", "").split("/")
    if len(parts) >= 2:
        return parts[1].replace("-", " ").title()
    return ""

def get_store_details(store_link, state):
    soup = get_soup(store_link["url"])
    if not soup:
        return None

    address = ""
    postal_code = ""
    address_tag = soup.find("address")
    if address_tag:
        address = address_tag.get_text(separator=" ", strip=True)
        postal_match = re.search(r"\b\d{5}\b", address)
        if postal_match:
            postal_code = postal_match.group()

    maps_cid_url = ""
    for a in soup.select("a[href]"):
        href = a.get("href", "")
        if "google.com/maps" in href and "cid=" in href:
            maps_cid_url = href
            break

    return {
        "store_id":      make_store_id(store_link["url"]),
        "name":          store_link["name"],
        "state":         state["name"],
        "state_code":    state["code"],
        "city":          extract_city(store_link["url"]),
        "address":       address,
        "postal_code":   postal_code,
        "subway_url":    store_link["url"],
        "maps_cid_url":  maps_cid_url,
        "maps_full_url": ""
    }

def save_store(con, d):
    con.execute("""
        INSERT OR IGNORE INTO stores
        (store_id, name, state, state_code, city, address, postal_code,
         subway_url, maps_cid_url, maps_full_url)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, [
        d["store_id"], d["name"], d["state"], d["state_code"],
        d["city"], d["address"], d["postal_code"],
        d["subway_url"], d["maps_cid_url"], d["maps_full_url"]
    ])

def already_discovered(con, url):
    result = con.execute(
        "SELECT COUNT(*) FROM stores WHERE store_id = ?",
        [make_store_id(url)]
    ).fetchone()
    return result[0] > 0

def run_discovery():
    con = duckdb.connect(DB_PATH)
    states = get_state_links()
    total = 0

    for state in states:
        time.sleep(1)
        store_links = get_stores_from_state(state)

        for store_link in store_links:
            if already_discovered(con, store_link["url"]):
                print(f"      [Skip] {store_link['name']}")
                continue

            print(f"      Fetching: {store_link['name']} ({extract_city(store_link['url'])})")
            details = get_store_details(store_link, state)
            time.sleep(1.5)

            if details:
                save_store(con, details)
                con.commit()
                total += 1
                maps = details["maps_cid_url"] or "NOT FOUND"
                print(f"        Saved — CID: {maps}")

    con.close()
    print(f"\nDiscovery complete. Total stores saved: {total}")

if __name__ == "__main__":
    run_discovery()