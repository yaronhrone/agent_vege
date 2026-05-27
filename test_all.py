"""Quick test for all scrapers (no email sent)."""

import asyncio
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).parent))

from scrapers.moonsite import scrape as moonsite_scrape
import scrapers.moag as moag_scraper
import scrapers.noyhasade as noyhasade_scraper


async def main():
    print("\n=== מועצת הצמחים ===")
    p1 = moonsite_scrape("https://plants.moonsite.co.il/")
    print(f"  {len(p1)} מוצרים")
    for p in p1[:3]:
        print(f"  {p['product']:30s}  {p['price']:.2f} {p['unit']}")

    print("\n=== רשות ירקות ופירות (מוא\"ג) ===")
    p2 = await moag_scraper.scrape("https://prices.moag.gov.il/")
    print(f"  {len(p2)} מוצרים")
    for p in p2[:3]:
        print(f"  {p['product']:30s}  {p['price']:.2f} {p['unit']}")

    print("\n=== נוי השדה ===")
    p3 = await noyhasade_scraper.scrape(
        "https://noyhasade.co.il/product-category/%D7%99%D7%A8%D7%A7%D7%95%D7%AA/"
    )
    print(f"  {len(p3)} מוצרים")
    for p in p3[:3]:
        print(f"  {p['product']:30s}  {p['price']:.2f} {p['unit']}")


asyncio.run(main())
