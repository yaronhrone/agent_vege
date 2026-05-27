"""
Scrapes moonsite (מועצת הצמחים) and pushes results as JSON to the Hamaha ordering system.
Run manually:  python push_market_prices.py
"""

import json
import os
import sys
from pathlib import Path
from datetime import date

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

load_dotenv(ROOT / ".env")

import scrapers.moonsite as moonsite_scraper

CREDENTIALS = ROOT / "config" / "credentials.json"


def load_api_config() -> dict:
    with open(CREDENTIALS, encoding="utf-8") as f:
        creds = json.load(f)
    cfg = creds.get("hamaha_api", {})
    key = os.environ.get("MARKET_AGENT_SECRET", "")
    if not key or key.startswith("REPLACE_"):
        raise ValueError(
            "Missing API key – set MARKET_AGENT_SECRET in the .env file"
        )
    cfg["key"] = key
    return cfg


def _convert_to_api_format(products: list[dict]) -> list[dict]:
    """
    Moonsite scraper returns one row per (product, category).
    API expects one item per product with price_grade_a and price_premium.
    """
    merged: dict[str, dict] = {}
    today = str(date.today())
    for row in products:
        name = row["product"].strip()
        if name not in merged:
            merged[name] = {"product_name": name, "market_date": today}
        if row.get("category") == "סוג א'":
            merged[name]["price_grade_a"] = row["price"]
        elif row.get("category") == "מובחר":
            merged[name]["price_premium"] = row["price"]
    return list(merged.values())


def push_to_hamaha(products: list[dict], cfg: dict) -> None:
    prices = _convert_to_api_format(products)
    payload = {"prices": prices}
    headers = {
        "Authorization": f"Api-Key {cfg['key']}",
        "Content-Type": "application/json",
    }
    resp = requests.post(cfg["url"], json=payload, headers=headers, timeout=30)
    resp.raise_for_status()
    print(f"  [OK] {resp.status_code} – {len(prices)} products sent")


def main():
    print(f"\n{'='*50}")
    print(f"  Push Market Prices – {date.today()}")
    print(f"{'='*50}\n")

    cfg = load_api_config()

    print("  [SCRAPING] מועצת הצמחים ...")
    products = moonsite_scraper.scrape("https://plants.moonsite.co.il/")
    print(f"  [OK] {len(products)} products scraped")

    print(f"  [PUSH] Sending to {cfg['url']} ...")
    push_to_hamaha(products, cfg)

    print("\nDone.\n")


if __name__ == "__main__":
    main()
