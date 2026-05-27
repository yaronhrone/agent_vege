"""
Main orchestrator – scrapes all enabled sites, saves to DB, sends email.
Run directly or via Windows Task Scheduler.
"""

import asyncio
import json
import sys
from pathlib import Path
from datetime import date

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from database import Database
from email_sender import send_email
import scrapers.moonsite as moonsite_scraper
import scrapers.moag as moag_scraper
import scrapers.noyhasade as noyhasade_scraper

SITES_JSON = ROOT / "config" / "sites.json"

SCRAPER_MAP = {
    "moonsite":   (moonsite_scraper.scrape,  False),   # (fn, is_async)
    "moag":       (moag_scraper.scrape,      True),
    "noyhasade":  (noyhasade_scraper.scrape, True),
}


async def run():
    today = date.today()
    db = Database()

    with open(SITES_JSON, encoding="utf-8") as f:
        sites = json.load(f)["sites"]

    all_results: dict[str, list[dict]] = {}

    for site in sites:
        if not site.get("enabled", True):
            print(f"  [SKIP] {site['name']} (disabled)")
            continue

        scraper_key = site["scraper"]
        if scraper_key not in SCRAPER_MAP:
            print(f"  [WARN] No scraper found for: {scraper_key}")
            continue

        fn, is_async = SCRAPER_MAP[scraper_key]
        print(f"  [SCRAPING] {site['name']} ...")

        try:
            products = await fn(site["url"]) if is_async else fn(site["url"])
            all_results[site["name"]] = products
            db.save_prices(today, site["name"], products)
            print(f"  [OK] {len(products)} products found")
        except Exception as e:
            print(f"  [ERROR] {e}")
            all_results[site["name"]] = []

    print("\n  [EMAIL] Sending report ...")
    try:
        send_email(all_results, today)
        print("  [OK] Email sent successfully")
    except Exception as e:
        print(f"  [ERROR] Failed to send email: {e}")

    db.close()


if __name__ == "__main__":
    print(f"\n{'='*50}")
    print(f"  Vegetable Price Agent – {date.today()}")
    print(f"{'='*50}\n")
    asyncio.run(run())
    print("\nDone.\n")
