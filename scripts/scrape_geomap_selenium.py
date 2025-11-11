
#!/usr/bin/env python3
import argparse, csv, json, os, sys, time
from dataclasses import dataclass, asdict
from typing import List, Dict
from urllib.parse import urlparse, urlencode, urlunparse, parse_qs

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException, TimeoutException
from webdriver_manager.chrome import ChromeDriverManager

SELECTORS: Dict[str, str] = {
    "listing_items": "a[href*='/objekt/'], article a[href*='/objekt/']",
    "next_button": "a[aria-label='Nächste Seite'], a[rel='next'], button[aria-label='Weiter']",
    "title": "h1, h1 span",
    "price": "[data-testid='price'], .price, section:has(h2:contains('Preis')) .price",
    "price_per_sqm": "[data-testid='price-per-sqm'], .price-per-sqm",
    "address_block": "address, [data-testid='address'], .address",
    "vendor_block": "section:has(h2:contains('Anbieter')), [data-testid='vendor'], .vendor",
    "vendor_phone": "a[href^='tel:'], [data-testid='vendor-phone']",
    "image": "img[src]",
    "description": "section:has(h2:contains('Beschreibung')), [data-testid='description']",
}

@dataclass
class Offer:
    url: str
    title: str = ""
    price: str = ""
    price_per_sqm: str = ""
    living_space: str = ""
    property_space: str = ""
    rooms: str = ""
    construction_year: str = ""
    energy_label: str = ""
    energy_consumption: str = ""
    address: str = ""
    vendor: str = ""
    vendor_phone: str = ""
    image: str = ""
    description: str = ""

def _text(el) -> str:
    try: return el.text.strip()
    except: return ""

def find_text_css(driver, css: str) -> str:
    try:
        el = driver.find_element(By.CSS_SELECTOR, css)
        t = _text(el)
        if t: return t
    except NoSuchElementException:
        pass
    return ""

def find_text_xpath(driver, xp: str) -> str:
    try:
        el = driver.find_element(By.XPATH, xp)
        return _text(el)
    except NoSuchElementException:
        return ""

def find_attr_css(driver, css: str, attr: str) -> str:
    try:
        el = driver.find_element(By.CSS_SELECTOR, css)
        v = (el.get_attribute(attr) or "").strip()
        return v
    except NoSuchElementException:
        return ""

def wait_body(driver, timeout=15):
    WebDriverWait(driver, timeout).until(EC.presence_of_element_located((By.TAG_NAME, "body")))

def collect_listing_links(driver) -> List[str]:
    links = []
    try:
        items = driver.find_elements(By.CSS_SELECTOR, SELECTORS["listing_items"])
        for a in items:
            href = a.get_attribute("href")
            if href and "/objekt/" in href and href not in links:
                links.append(href)
    except Exception:
        pass
    return links

def goto_next_page(driver) -> bool:
    try:
        btn = driver.find_element(By.CSS_SELECTOR, SELECTORS["next_button"])
        driver.execute_script("arguments[0].click();", btn)
        WebDriverWait(driver, 10).until(EC.staleness_of(btn))
        wait_body(driver, 10)
        return True
    except Exception:
        url = driver.current_url
        pr = urlparse(url)
        qs = parse_qs(pr.query)
        page = int(qs.get("page", ["1"])[0])
        qs["page"] = [str(page + 1)]
        new_query = urlencode({k: v[0] for k, v in qs.items()})
        new_url = urlunparse((pr.scheme, pr.netloc, pr.path, pr.params, new_query, pr.fragment))
        if new_url != url:
            driver.get(new_url)
            time.sleep(2)
            return True
    return False

def scrape(start_url: str, pages: int, headless: bool, user_data_dir: str=None, profile: str=None, delay: float=1.0) -> List[Offer]:
    opts = webdriver.ChromeOptions()
    if headless: opts.add_argument("--headless=new")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--window-size=1400,1000")
    if user_data_dir: opts.add_argument(f"--user-data-dir={user_data_dir}")
    if profile: opts.add_argument(f"--profile-directory={profile}")

    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=opts)
    driver.get(start_url)
    time.sleep(3)

    offers: List[Offer] = []
    for p in range(1, pages+1):
        links = collect_listing_links(driver)
        for href in links:
            driver.execute_script("window.open(arguments[0], '_blank');", href)
            driver.switch_to.window(driver.window_handles[-1])
            try: wait_body(driver, 15)
            except TimeoutException: pass
            time.sleep(delay)

            item = Offer(url=href)
            item.title = find_text_css(driver, SELECTORS["title"]) or find_text_xpath(driver, "//h1")
            item.price = find_text_css(driver, SELECTORS["price"])
            item.price_per_sqm = find_text_css(driver, SELECTORS["price_per_sqm"])
            item.rooms = find_text_xpath(driver, "//*[contains(., 'Zimmer')]")
            item.living_space = find_text_xpath(driver, "//*[contains(., 'Wohnfläche')]")
            item.property_space = find_text_xpath(driver, "//*[contains(., 'Grundstück')]")
            item.construction_year = find_text_xpath(driver, "//*[contains(., 'Baujahr')]")
            item.energy_label = find_text_xpath(driver, "//*[contains(., 'Energieeffizienz') or contains(., 'Energieklasse')]")
            item.energy_consumption = find_text_xpath(driver, "//*[contains(., 'kWh') and contains(., 'm²')]")
            item.address = find_text_css(driver, SELECTORS["address_block"])
            item.vendor = find_text_css(driver, SELECTORS["vendor_block"])
            item.vendor_phone = find_text_css(driver, SELECTORS["vendor_phone"])
            item.image = find_attr_css(driver, SELECTORS["image"], "src")
            item.description = find_text_css(driver, SELECTORS["description"])
            offers.append(item)

            driver.close()
            driver.switch_to.window(driver.window_handles[0])
            time.sleep(0.2)

        if p < pages:
            if not goto_next_page(driver):
                break

    driver.quit()
    return offers

def save_csv(rows: List[Offer], path: str):
    if not rows:
        print("Keine Daten."); return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    cols = list(asdict(rows[0]).keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow(asdict(r))
    print(f"CSV -> {path} ({len(rows)} Zeilen)")

def save_json(rows: List[Offer], path: str):
    if not rows: return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump([asdict(r) for r in rows], f, ensure_ascii=False, indent=2)
    print(f"JSON -> {path}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start-url", required=True)
    ap.add_argument("--pages", type=int, default=5)
    ap.add_argument("--outfile", default="data/scraped_offers.csv")
    ap.add_argument("--json-out", default=None)
    ap.add_argument("--headless", default="true", choices=["true","false"])
    ap.add_argument("--chrome-user-data-dir", default=None)
    ap.add_argument("--chrome-profile", default=None)
    ap.add_argument("--delay", type=float, default=1.0)
    args = ap.parse_args()

    rows = scrape(
        start_url=args.start_url,
        pages=args.pages,
        headless=(args.headless.lower()=="true"),
        user_data_dir=args.chrome_user_data_dir,
        profile=args.chrome_profile,
        delay=args.delay
    )
    save_csv(rows, args.outfile)
    if args.json_out:
        save_json(rows, args.json_out)

if __name__ == "__main__":
    main()
