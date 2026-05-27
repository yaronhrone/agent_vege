import sys, requests
from pathlib import Path
from bs4 import BeautifulSoup

sys.stdout.reconfigure(encoding='utf-8')

headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
resp = requests.get("https://plants.moonsite.co.il/", headers=headers, timeout=30)
resp.encoding = "utf-8"
soup = BeautifulSoup(resp.text, "lxml")

tables = soup.find_all("table")
print(f"Total tables: {len(tables)}\n")

for t_idx, table in enumerate(tables):
    rows = table.find_all("tr")
    if len(rows) < 3:
        continue
    print(f"=== Table {t_idx+1}: {len(rows)} rows ===")
    for row in rows[:8]:
        cells = [c.get_text(strip=True) for c in row.find_all(["td","th"])]
        print(f"  {cells}")
    print()
