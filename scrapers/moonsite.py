"""
Scraper for plants.moonsite.co.il – Plant Council daily wholesale prices.
Table header: תאריך | שם ירק | סוג א' (ש"ח) | מובחר (ש"ח)
The page shows ~40 items by default; we submit the form to get 140+.
"""

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://plants.moonsite.co.il/"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "he-IL,he;q=0.9",
}


def scrape(url: str) -> list[dict]:
    """Returns list of {product, price, unit, category, source}."""
    products = []

    # First load: get form fields + initial data
    try:
        resp = requests.get(BASE_URL, headers=HEADERS, timeout=30)
        resp.encoding = "utf-8"
        soup = BeautifulSoup(resp.text, "lxml")
    except Exception as e:
        print(f"  [moonsite] HTTP error: {e}")
        return []

    # Try to request 140 items per page via the form
    extended_soup = _request_more(soup) or soup

    products = _parse_price_table(extended_soup)

    # If still limited, also parse the original page's table
    if len(products) < 10:
        products = _parse_price_table(soup)

    return products


def _request_more(soup: BeautifulSoup) -> BeautifulSoup | None:
    """Submit the search form with 140 items/page to get full results."""
    form = soup.find("form")
    if not form:
        return None

    data: dict[str, str] = {}
    for inp in form.find_all(["input", "select"]):
        name = inp.get("name")
        if not name:
            continue
        val = inp.get("value", "")
        # Keep existing values for hidden/text fields
        if inp.name == "select":
            selected = inp.find("option", selected=True)
            val = selected["value"] if selected else ""
        data[name] = val

    # Set items-per-page to max (140 as seen in pagination text)
    for key in list(data.keys()):
        if "per" in key.lower() or "page" in key.lower() or "items" in key.lower():
            data[key] = "140"

    try:
        resp = requests.post(
            BASE_URL,
            data=data,
            headers={**HEADERS, "Referer": BASE_URL},
            timeout=30,
        )
        resp.encoding = "utf-8"
        return BeautifulSoup(resp.text, "lxml")
    except Exception:
        return None


def _parse_price_table(soup: BeautifulSoup) -> list[dict]:
    """Find the price table (by its header row) and extract all product rows."""
    products = []

    # Find the table whose first header row contains 'שם ירק'
    price_table = None
    for table in soup.find_all("table"):
        header_text = table.get_text()
        if "שם ירק" in header_text and "סוג א" in header_text:
            price_table = table
            break

    if not price_table:
        print("  [moonsite] Price table not found")
        return []

    rows = price_table.find_all("tr")
    for row in rows:
        cells = [c.get_text(strip=True) for c in row.find_all(["td", "th"])]
        if len(cells) < 3:
            continue

        # Header row – skip
        if cells[1] in ("שם ירק", "מוצר", "פריט"):
            continue

        # Expected: date | name | grade_a | premium
        if len(cells) >= 4:
            name = cells[1].strip()
            grade_a_raw = cells[2]
            premium_raw = cells[3]
        elif len(cells) == 3:
            name = cells[0].strip()
            grade_a_raw = cells[1]
            premium_raw = cells[2]
        else:
            continue

        if not name or name == cells[0]:   # skip if name looks like a date
            continue

        for label, raw in [("סוג א'", grade_a_raw), ("מובחר", premium_raw)]:
            price = _parse_price(raw)
            if price is None:
                continue
            products.append({
                "product": name,
                "price": price,
                "unit": 'ש"ח/ק"ג',
                "category": label,
                "source": "מועצת הצמחים",
            })

    return products


def _parse_price(raw: str) -> float | None:
    if not raw:
        return None
    clean = raw.replace(",", ".").replace("₪", "").replace('ש"ח', "").strip()
    if "-" in clean:
        parts = clean.split("-")
        try:
            vals = [float(p.strip()) for p in parts if p.strip()]
            return round(sum(vals) / len(vals), 2) if vals else None
        except ValueError:
            return None
    try:
        v = float(clean)
        return v if 0 < v < 10000 else None
    except ValueError:
        return None
