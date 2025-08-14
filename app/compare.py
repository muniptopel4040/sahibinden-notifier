import re, pandas as pd
from .regions import EXCLUDED_CITIES
from .utils import extract_first_int, pct_delta

def normalize_record(rec):
    d = rec.get("details", {})
    title = rec.get("title", "") or ""
    # Try to pull fields
    def get_any(keys):
        for k in keys:
            for kk in d.keys():
                if k.lower() in kk.lower():
                    return d[kk]
        return None

    brand = get_any(["Marka"])
    series = get_any(["Seri"])
    model = get_any(["Model"])
    year = extract_first_int(get_any(["Yıl","Model Yılı"]) or "")
    km = extract_first_int(get_any(["Kilometre","KM"]) or "")
    fuel = (get_any(["Yakıt","Yakıt Tipi","Yakıt Türü"]) or "").strip()
    from_whom = (get_any(["Kimden"]) or "").strip()
    city = None
    # İl / İlçe may appear as "İl / İlçe"
    loc = get_any(["İl","İl / İlçe","Konum","Adres"])
    if loc:
        city = re.split(r'[,/|-]', loc)[0].strip()

    price = rec.get("price_try")

    key = " ".join([str(x) for x in [brand, series, model, year] if x])
    key = re.sub(r'\s+', ' ', key).strip()

    return {
        "url": rec.get("url"),
        "title": title,
        "brand": brand, "series": series, "model": model, "year": year,
        "km": km, "fuel": fuel, "from_whom": from_whom, "city": city,
        "price_try": price, "group_key": key
    }

def filter_records(df):
    if df.empty:
        return df
    # Fuel: Benzin or Dizel (include strings containing those words)
    mask_fuel = df["fuel"].str.contains("benzin", case=False, na=False) | df["fuel"].str.contains("dizel", case=False, na=False)
    # KM <= 240,000
    mask_km = (df["km"].fillna(10**9) <= 240000)
    # Only 'Sahibinden' (not 'Galeriden')
    mask_owner = df["from_whom"].str.contains("Sahibinden", case=False, na=False) & ~df["from_whom"].str.contains("Galeriden", case=False, na=False)
    # Exclude cities in Eastern + Southeastern
    mask_city = ~df["city"].isin(EXCLUDED_CITIES)
    return df[mask_fuel & mask_km & mask_owner & mask_city].copy()

def find_deals(df):
    if df.empty:
        return df, pd.DataFrame()
    # Compute median by group and delta%
    g = df.groupby("group_key")["price_try"].median().rename("group_median").reset_index()
    merged = df.merge(g, on="group_key", how="left")
    merged["discount_pct"] = merged.apply(lambda r: pct_delta(r["price_try"], r["group_median"]), axis=1)
    # Sort best (most negative) first
    deals = merged.sort_values(["discount_pct", "price_try"], ascending=[True, True])
    return merged, deals
