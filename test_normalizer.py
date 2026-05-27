"""Shows how products get normalized and grouped."""
import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from scrapers.moonsite import scrape as moonsite_scrape
from normalizer import normalize, group_products

# Test normalization rules
print("=== Normalization examples ===")
tests = [
    "בצל סגול ייבוא",
    "אבטיח סידלס במיכלים",
    "גזר באריזה קמעונית איכות מעולה",
    "ברוקולי באריזה קמעונית",
    "בטטות איכות מעולה",
    "פלפל אדום ייבוא",
    "אבוקדו האס",
    "אבוקדו ריד",
    "עגבניה שרי",
]
for t in tests:
    print(f"  '{t}'  =>  '{normalize(t)}'")

# Test with real moonsite data
print("\n=== Grouping moonsite data ===")
products = moonsite_scrape("https://plants.moonsite.co.il/")
fake_results = {"מועצת הצמחים": products}
grouped = group_products(fake_results)

# Show products where normalization merged variants (only one source, so show all)
print(f"  Raw products:    {len(products)}")
print(f"  After grouping:  {len(grouped)}")
print(f"  Saved rows:      {len(products) - len(grouped)}")
