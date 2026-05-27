"""
Scraper for prices.moag.gov.il - Ministry of Agriculture price comparison.
Uses Playwright because the site is a JavaScript SPA (Angular/React).
Intercepts API network requests to get raw price data.
"""

import json
import asyncio
from playwright.async_api import async_playwright


async def scrape(url: str) -> list[dict]:
    """Returns list of {product, price, unit, category, source}."""
    products = []
    api_data = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                       "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            locale="he-IL",
        )
        page = await context.new_page()

        # Intercept JSON API responses
        async def handle_response(response):
            if "moag.gov.il" in response.url and response.status == 200:
                ct = response.headers.get("content-type", "")
                if "json" in ct:
                    try:
                        data = await response.json()
                        api_data.append({"url": response.url, "data": data})
                    except Exception:
                        pass

        page.on("response", handle_response)

        try:
            await page.goto("https://prices.moag.gov.il/", timeout=60000)
            await page.wait_for_load_state("networkidle", timeout=30000)
            await asyncio.sleep(3)
        except Exception as e:
            print(f"  [moag] Page load error: {e}")

        # Try to parse intercepted API data
        for item in api_data:
            parsed = _parse_api_response(item["data"])
            products.extend(parsed)

        # Fallback: parse rendered DOM if no API data
        if not products:
            products = await _parse_dom(page)

        await browser.close()

    return products


async def _parse_dom(page) -> list[dict]:
    """Parse the rendered DOM for price table rows."""
    products = []
    try:
        rows = await page.query_selector_all("tr, .price-row, [class*='row']")
        for row in rows:
            text = await row.inner_text()
            cells = [c.strip() for c in text.split("\t") if c.strip()]
            if len(cells) >= 2:
                name = cells[0]
                for cell in cells[1:]:
                    price = _parse_price(cell)
                    if price and name and not name.isdigit():
                        products.append({
                            "product": name,
                            "price": price,
                            "unit": "ש\"ח/ק\"ג",
                            "category": "",
                            "source": "רשות ירקות ופירות",
                        })
                        break
    except Exception as e:
        print(f"  [moag] DOM parse error: {e}")
    return products


def _parse_api_response(data) -> list[dict]:
    """Try to extract products from various possible API response shapes."""
    products = []

    items = None
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        for key in ("data", "items", "products", "prices", "results"):
            if key in data and isinstance(data[key], list):
                items = data[key]
                break

    if not items:
        return []

    for item in items:
        if not isinstance(item, dict):
            continue
        name = (item.get("name") or item.get("productName") or
                item.get("itemName") or item.get("שם") or "")
        price_raw = (item.get("price") or item.get("avgPrice") or
                     item.get("מחיר") or item.get("value") or "")
        price = _parse_price(str(price_raw))
        if name and price:
            products.append({
                "product": str(name),
                "price": price,
                "unit": item.get("unit", "ש\"ח/ק\"ג"),
                "category": str(item.get("category", item.get("קטגוריה", ""))),
                "source": "רשות ירקות ופירות",
            })

    return products


def _parse_price(raw: str) -> float | None:
    if not raw:
        return None
    clean = str(raw).replace(",", ".").replace("₪", "").replace("ש\"ח", "").strip()
    if "-" in clean:
        parts = clean.split("-")
        try:
            return round(sum(float(p) for p in parts) / len(parts), 2)
        except ValueError:
            return None
    try:
        v = float(clean)
        return v if 0 < v < 10000 else None
    except ValueError:
        return None
