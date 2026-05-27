"""
Scraper for noyhasade.co.il - Nuxt.js vegetable store.
Uses Playwright to render JS and scrape all vegetable sub-categories.
"""

import asyncio
from playwright.async_api import async_playwright


SUBCATEGORY_PATHS = [
    "/product-category/%D7%99%D7%A8%D7%A7%D7%95%D7%AA/%D7%99%D7%A8%D7%A7-%D7%95%D7%A2%D7%A9%D7%91%D7%99-%D7%AA%D7%99%D7%91%D7%95%D7%9C/",
    "/product-category/%D7%99%D7%A8%D7%A7%D7%95%D7%AA/%D7%99%D7%A8%D7%A7%D7%95%D7%AA-%D7%92%D7%99%D7%A0%D7%94/",
    "/product-category/%D7%99%D7%A8%D7%A7%D7%95%D7%AA/%D7%97%D7%A1%D7%95%D7%AA-%D7%95%D7%A0%D7%91%D7%98%D7%99%D7%9D/",
    "/product-category/%D7%99%D7%A8%D7%A7%D7%95%D7%AA/%D7%99%D7%A8%D7%A7%D7%95%D7%AA-%D7%A9%D7%95%D7%A8%D7%A9/",
    "/product-category/%D7%99%D7%A8%D7%A7%D7%95%D7%AA/%D7%A4%D7%98%D7%A8%D7%99%D7%95%D7%AA-%D7%95%D7%A4%D7%A8%D7%97%D7%99-%D7%9E%D7%90%D7%9B%D7%9C/",
]

BASE_URL = "https://noyhasade.co.il"


async def scrape(url: str) -> list[dict]:
    """Returns list of {product, price, unit, category, source}."""
    products = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                       "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            locale="he-IL",
        )
        page = await context.new_page()

        urls_to_scrape = [BASE_URL + path for path in SUBCATEGORY_PATHS]
        urls_to_scrape.insert(0, url)  # also scrape the main vegetables page

        seen_urls = set()
        for page_url in urls_to_scrape:
            if page_url in seen_urls:
                continue
            seen_urls.add(page_url)

            page_products = await _scrape_page(page, page_url)
            products.extend(page_products)
            await asyncio.sleep(1)

        await browser.close()

    # Deduplicate by product name
    seen = set()
    unique = []
    for p in products:
        key = p["product"].strip()
        if key and key not in seen:
            seen.add(key)
            unique.append(p)

    return unique


async def _scrape_page(page, url: str) -> list[dict]:
    products = []
    try:
        await page.goto(url, timeout=45000)
        await page.wait_for_load_state("networkidle", timeout=20000)
        await asyncio.sleep(2)
    except Exception as e:
        print(f"  [noyhasade] Failed to load {url}: {e}")
        return []

    # WooCommerce product selectors (common patterns)
    selectors = [
        "li.product",
        ".product-item",
        "article.product",
        "[class*='product_item']",
        ".woocommerce-loop-product__title",
    ]

    for selector in selectors:
        items = await page.query_selector_all(selector)
        if not items:
            continue

        for item in items:
            name = await _extract_text(item, [
                ".woocommerce-loop-product__title",
                "h2.product-title",
                "h2",
                ".product-name",
                "[class*='title']",
            ])
            price = await _extract_price(item, [
                ".price ins .amount",
                ".price .amount",
                ".woocommerce-Price-amount",
                "span.price",
                "[class*='price']",
            ])
            category = await _extract_text(item, [".product-category", ".cat-links"])

            if name and price is not None:
                products.append({
                    "product": name,
                    "price": price,
                    "unit": "ש\"ח",
                    "category": category or "",
                    "source": "נוי השדה",
                })
        break  # stop after first working selector

    # Fallback: look for price spans anywhere on page if nothing found
    if not products:
        products = await _fallback_scrape(page)

    return products


async def _fallback_scrape(page) -> list[dict]:
    """Last-resort: grab all product titles and prices visible on page."""
    products = []
    try:
        titles = await page.query_selector_all("h2, h3, .product-title, [class*='name']")
        amounts = await page.query_selector_all(".woocommerce-Price-amount, [class*='price'] bdi, [class*='amount']")

        for i, title_el in enumerate(titles):
            name = (await title_el.inner_text()).strip()
            if not name or len(name) > 80:
                continue
            price = None
            if i < len(amounts):
                raw = (await amounts[i].inner_text()).strip()
                price = _parse_price(raw)
            if name and price:
                products.append({
                    "product": name,
                    "price": price,
                    "unit": "ש\"ח",
                    "category": "",
                    "source": "נוי השדה",
                })
    except Exception as e:
        print(f"  [noyhasade] Fallback error: {e}")
    return products


async def _extract_text(element, selectors: list[str]) -> str:
    for sel in selectors:
        try:
            el = await element.query_selector(sel)
            if el:
                return (await el.inner_text()).strip()
        except Exception:
            continue
    return ""


async def _extract_price(element, selectors: list[str]) -> float | None:
    for sel in selectors:
        try:
            el = await element.query_selector(sel)
            if el:
                raw = (await el.inner_text()).strip()
                price = _parse_price(raw)
                if price:
                    return price
        except Exception:
            continue
    return None


def _parse_price(raw: str) -> float | None:
    if not raw:
        return None
    clean = str(raw).replace(",", ".").replace("₪", "").replace("ש\"ח", "").replace("​", "").strip()
    if "-" in clean:
        parts = clean.split("-")
        try:
            return round(sum(float(p) for p in parts) / len(parts), 2)
        except ValueError:
            return None
    try:
        v = float("".join(c for c in clean if c.isdigit() or c == "."))
        return v if 0 < v < 10000 else None
    except ValueError:
        return None
