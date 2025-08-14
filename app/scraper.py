import re
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeoutError
from .config import USER_AGENT, MAX_PAGES, REQUEST_DELAY_SECONDS
from .utils import wait_jitter, abs_url
from bs4 import BeautifulSoup

BASE_URL = "https://www.sahibinden.com/otomobil?sorting=date_desc"

def _extract_listing_links(html, base=BASE_URL):
    soup = BeautifulSoup(html, "lxml")
    links = set()
    # Grab all hrefs that look like car ad detail pages
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if "/ilan/vasita-otomobil" in href:
            links.add(abs_url(base, href.split("?")[0]))
    return list(links)

def _extract_texts_by_dt_dd(html):
    soup = BeautifulSoup(html, "lxml")
    mapping = {}
    # common detail layout uses dt/dd pairs
    for dt in soup.find_all("dt"):
        key = dt.get_text(strip=True)
        dd = dt.find_next_sibling("dd")
        if dd:
            val = dd.get_text(" ", strip=True)
            mapping[key] = val
    # Also collect any 'li' key:value patterns as fallback
    for li in soup.find_all("li"):
        txt = li.get_text(" ", strip=True)
        if ":" in txt and len(txt.split(":")) < 4 and len(txt) < 120:
            k,v = txt.split(":",1)
            if k.strip() and v.strip() and k.strip() not in mapping:
                mapping[k.strip()] = v.strip()
    return mapping

def _extract_price_try(html):
    soup = BeautifulSoup(html, "lxml")
    # Try common price containers
    cand = soup.find(attrs={"class": re.compile(r"(classified-price|price|detail-price)")})
    txt = cand.get_text(" ", strip=True) if cand else None
    if txt:
        # like "1.250.000 TL"
        num = re.sub(r"[^0-9]", "", txt)
        if num:
            return int(num)
    # fallback: search for TL number
    m = re.search(r'([\d\.\,]{5,})\s*TL', soup.get_text(" ", strip=True), re.I)
    if m:
        num = re.sub(r"[^0-9]", "", m.group(1))
        return int(num) if num else None
    return None

def fetch_recent_listing_urls(max_pages=MAX_PAGES):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(user_agent=USER_AGENT, viewport={"width": 1400, "height": 900})
        page = ctx.new_page()
        urls = set()
        try:
            page.goto(BASE_URL, timeout=45000)
            for i in range(max_pages):
                page.wait_for_load_state("domcontentloaded", timeout=45000)
                html = page.content()
                for u in _extract_listing_links(html):
                    urls.add(u)
                # go next page if exists
                try:
                    next_button = page.get_by_text("Sonraki").first
                    if next_button and next_button.is_enabled():
                        next_button.click()
                        wait_jitter(REQUEST_DELAY_SECONDS)
                    else:
                        break
                except PWTimeoutError:
                    break
        finally:
            ctx.close()
            browser.close()
        return list(urls)

def extract_listing_details(url):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(user_agent=USER_AGENT, viewport={"width": 1400, "height": 900})
        page = ctx.new_page()
        try:
            page.goto(url, timeout=45000)
            page.wait_for_load_state("domcontentloaded", timeout=45000)
            html = page.content()
            dtdd = _extract_texts_by_dt_dd(html)
            price = _extract_price_try(html)
            title = None
            try:
                title = page.title()
            except Exception:
                pass
            return {"url": url, "title": title, "price_try": price, "details": dtdd}
        finally:
            ctx.close()
            browser.close()
