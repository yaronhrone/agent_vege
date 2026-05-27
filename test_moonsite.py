import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from scrapers.moonsite import scrape

products = scrape("https://plants.moonsite.co.il/")
print(f"Products found: {len(products)}")
for p in products[:8]:
    print(f"  {p['product']:25s}  {p['price']:6.2f} {p['unit']}  [{p['category']}]")
