import os, sys, sqlite3, datetime, pandas as pd
from .scraper import fetch_recent_listing_urls, extract_listing_details
from .compare import normalize_record, filter_records, find_deals
from .notify import send_email, send_telegram
from .config import DB_PATH, RUN_LABEL, MAX_PAGES, REQUEST_DELAY_SECONDS
from .utils import wait_jitter, get_listing_id_from_url

def ensure_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS ads (
        id TEXT PRIMARY KEY,
        url TEXT,
        brand TEXT, series TEXT, model TEXT, year INTEGER,
        km INTEGER, fuel TEXT, from_whom TEXT, city TEXT,
        price_try INTEGER, group_key TEXT,
        first_seen TEXT, last_seen TEXT
    )
    """)
    con.commit()
    return con

def upsert(con, rec):
    cur = con.cursor()
    cur.execute("SELECT id, price_try FROM ads WHERE id=?", (rec["id"],))
    row = cur.fetchone()
    now = datetime.datetime.now().isoformat(timespec="seconds")
    if row:
        cur.execute("""UPDATE ads SET url=?, brand=?, series=?, model=?, year=?, km=?, fuel=?, from_whom=?,
            city=?, price_try=?, group_key=?, last_seen=? WHERE id=?
        """, (rec["url"], rec["brand"], rec["series"], rec["model"], rec["year"], rec["km"], rec["fuel"],
              rec["from_whom"], rec["city"], rec["price_try"], rec["group_key"], now, rec["id"]))
    else:
        cur.execute("""INSERT INTO ads (id, url, brand, series, model, year, km, fuel, from_whom, city,
            price_try, group_key, first_seen, last_seen)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (rec["id"], rec["url"], rec["brand"], rec["series"], rec["model"], rec["year"], rec["km"],
              rec["fuel"], rec["from_whom"], rec["city"], rec["price_try"], rec["group_key"], now, now))
    con.commit()

def run():
    con = ensure_db()
    urls = fetch_recent_listing_urls(MAX_PAGES)
    normalized = []
    for i, url in enumerate(urls, 1):
        try:
            det = extract_listing_details(url)
            rec = normalize_record(det)
            rec["id"] = get_listing_id_from_url(rec["url"] or url)
            upsert(con, rec)
            normalized.append(rec)
            wait_jitter(REQUEST_DELAY_SECONDS)
        except Exception as e:
            # continue robustly
            pass

    df = pd.DataFrame(normalized)
    filtered = filter_records(df)
    merged, deals = find_deals(filtered)

    # Build summaries
    today = datetime.datetime.now().strftime("%d %B %Y %H:%M")
    subject = f"🚗 Sahibinden Raporu – {today} – {RUN_LABEL}"
    lines = [f"<b>{today}</b> – <i>{RUN_LABEL}</i>", ""]
    top = deals.head(20)
    if top.empty:
        lines.append("Uygun kriterlerde ilan bulunamadı.")
    else:
        for _, r in top.iterrows():
            brand_line = " ".join([str(x) for x in [r.get('brand'), r.get('series'), r.get('model'), r.get('year')] if pd.notna(x)])
            disc = r.get("discount_pct")
            disc_txt = f"{disc:+.1f}%" if disc is not None else "n/a"
            lines.append(f"• <b>{brand_line}</b> – {int(r.get('km') or 0):,} km – {r.get('fuel') or ''} – <b>{int(r.get('price_try') or 0):,} TL</b> – {r.get('city') or ''} – <a href='{r.get('url')}'>İlan</a> – <i>Grup ortalamasına göre {disc_txt}</i>".replace(",", "."))

    html = "<br>".join(lines)

    # Send notifications
    ok_tg, msg_tg = send_telegram("\n".join([line.replace("<br>","\n") for line in lines]))
    ok_em, msg_em = send_email(subject, html)

    print("Telegram:", ok_tg, msg_tg)
    print("Email:", ok_em, msg_em)

if __name__ == "__main__":
    run()
