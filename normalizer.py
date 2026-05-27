"""
Normalizes product names so that variants of the same vegetable/fruit
collapse into one canonical row in the comparison table.

Two-pass approach:
  1. Strip known qualifier words (automatic).
  2. Apply manual alias overrides from config/product_aliases.json.
"""

import json
import re
from pathlib import Path

ALIASES_PATH = Path(__file__).parent / "config" / "product_aliases.json"

# Words/phrases that are stripped before comparing names.
# Order matters: longer phrases first to avoid partial matches.
QUALIFIERS = [
    # origin
    "ייבוא לארץ", "ייבוא", "מקומי", "ארצי", "מיובא",
    # quality / grade
    "איכות מעולה", "מובחר", "סוג א", "פרימיום", "premium",
    # packaging
    "באריזה קמעונית", "אריזה קמעונית", "בשקית", "בתפזורת",
    # size
    "קטן", "גדול", "בינוני", "ענק", "מיני", "אישי", "בייבי",
    # processing
    "קלוף", "פרוס", "קצוץ", "טרי", "יבש",
    # misc
    "ממוצע", "מינימום", "מקסימום", "סידלס",
]

# Regex: each qualifier as a whole word (Hebrew word boundaries are spaces/punctuation)
_QUALIFIER_RE = re.compile(
    r"(?<!\w)(" + "|".join(re.escape(q) for q in QUALIFIERS) + r")(?!\w)",
    re.IGNORECASE,
)


def _load_aliases() -> dict[str, str]:
    if ALIASES_PATH.exists():
        with open(ALIASES_PATH, encoding="utf-8") as f:
            return json.load(f)
    return {}


def _auto_normalize(name: str) -> str:
    """Strip qualifier words and clean up whitespace."""
    cleaned = _QUALIFIER_RE.sub("", name)
    # Collapse multiple spaces and strip surrounding whitespace/punctuation
    cleaned = re.sub(r"[\s\"',()\[\]]+", " ", cleaned).strip(" -–")
    return cleaned or name


def normalize(name: str, aliases: dict[str, str] | None = None) -> str:
    """Return the canonical product name for a given raw name."""
    if aliases is None:
        aliases = _load_aliases()

    # 1. Check manual alias first (exact match)
    if name in aliases:
        return aliases[name]

    # 2. Auto-strip qualifiers
    base = _auto_normalize(name)

    # 3. Check manual alias on the stripped name too
    return aliases.get(base, base)


def group_products(all_results: dict[str, list[dict]]) -> dict[str, dict[str, float]]:
    """
    Given {source: [product_dicts]}, returns:
      {canonical_name: {source: cheapest_price}}

    When a source has multiple variants of the same canonical product,
    the cheapest price wins.
    """
    aliases = _load_aliases()

    # canonical → source → cheapest price
    grouped: dict[str, dict[str, float]] = {}

    for source, products in all_results.items():
        for p in products:
            canonical = normalize(p["product"], aliases)
            price = p["price"]

            if canonical not in grouped:
                grouped[canonical] = {}

            existing = grouped[canonical].get(source)
            if existing is None or price < existing:
                grouped[canonical][source] = price

    return grouped
