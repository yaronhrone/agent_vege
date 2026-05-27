"""
Builds and sends the HTML price-comparison email via Gmail SMTP.
Products with variant names are merged into one row via normalizer.py.
"""

import json
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from datetime import date
from jinja2 import Environment, FileSystemLoader
from normalizer import group_products


CREDS_PATH = Path(__file__).parent / "config" / "credentials.json"
TEMPLATE_DIR = Path(__file__).parent / "templates"

HEBREW_MONTHS = [
    "", "ינואר", "פברואר", "מרץ", "אפריל", "מאי", "יוני",
    "יולי", "אוגוסט", "ספטמבר", "אוקטובר", "נובמבר", "דצמבר"
]


def send_email(all_results: dict[str, list[dict]], day: date):
    creds = _load_creds()
    html = _build_html(all_results, day)

    date_str = f"{day.day} ב{HEBREW_MONTHS[day.month]} {day.year}"
    subject = f"מחירי ירקות ופירות – {date_str}"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = creds["sender"]
    msg["To"] = creds["recipient"]
    msg.attach(MIMEText(html, "html", "utf-8"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(creds["sender"], creds["app_password"])
        server.sendmail(creds["sender"], creds["recipient"], msg.as_string())


def _load_creds() -> dict:
    with open(CREDS_PATH, encoding="utf-8") as f:
        return json.load(f)["email"]


def _build_html(all_results: dict[str, list[dict]], day: date) -> str:
    sources = [s for s, prods in all_results.items() if prods]

    # Group products by canonical name (merges variants like "בצל סגול ייבוא" → "בצל סגול")
    grouped = group_products(all_results)

    # Build sorted rows
    rows = []
    cheapest_count = 0
    for canonical in sorted(grouped.keys()):
        prices = grouped[canonical]
        if not prices:
            continue
        cheapest_src = min(prices, key=prices.get)
        cheapest_count += 1
        rows.append({
            "product": canonical,
            "prices": prices,
            "cheapest": cheapest_src,
        })

    date_display = (
        f"{day.day} ב{HEBREW_MONTHS[day.month]} {day.year}"
        if 1 <= day.month <= 12 else str(day)
    )

    env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)))
    template = env.get_template("email.html")
    return template.render(
        date_display=date_display,
        sources=sources,
        rows=rows,
        total_products=len(rows),
        total_sources=len(sources),
        cheapest_count=cheapest_count,
    )
