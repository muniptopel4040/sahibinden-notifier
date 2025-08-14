import re, time, random, unicodedata
from urllib.parse import urljoin, urlparse

def slugify(s: str) -> str:
    s = ''.join(c for c in unicodedata.normalize('NFKD', s) if not unicodedata.combining(c))
    s = re.sub(r'[^a-zA-Z0-9\- ]+', '', s).strip().lower().replace(" ", "-")
    return re.sub(r'-+', '-', s)

def extract_first_int(text: str):
    if not text:
        return None
    text = text.replace(".", "").replace(",", "")
    m = re.search(r'\d+', text)
    return int(m.group()) if m else None

def wait_jitter(min_max=(2,4)):
    lo, hi = min_max
    time.sleep(random.uniform(lo, hi))

def get_listing_id_from_url(url: str):
    m = re.search(r'/ilan/[^/]+/[^/]+-(\d+)', url)
    if m:
        return m.group(1)
    # fallback: any long digit sequence
    m = re.search(r'(\d{6,})', url)
    return m.group(1) if m else slugify(url)

def is_absolute(url: str) -> bool:
    return bool(urlparse(url).netloc)

def abs_url(base, href):
    return href if is_absolute(href) else urljoin(base, href)

def pct_delta(value, baseline):
    try:
        return round(100.0*(value - baseline)/baseline, 2)
    except Exception:
        return None
