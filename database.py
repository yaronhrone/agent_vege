"""
SQLite price history database.
Stores daily prices per source and product, and retrieves comparison data.
"""

import sqlite3
from pathlib import Path
from datetime import date, timedelta


DB_PATH = Path(__file__).parent / "data" / "prices.db"


class Database:
    def __init__(self):
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(DB_PATH))
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS prices (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                date        TEXT NOT NULL,
                source      TEXT NOT NULL,
                product     TEXT NOT NULL,
                price       REAL NOT NULL,
                unit        TEXT,
                category    TEXT,
                created_at  TEXT DEFAULT (datetime('now'))
            );
            CREATE INDEX IF NOT EXISTS idx_date_source ON prices(date, source);
            CREATE INDEX IF NOT EXISTS idx_product     ON prices(product);
        """)
        self.conn.commit()

    def save_prices(self, day: date, source: str, products: list[dict]):
        day_str = day.isoformat()
        # Remove today's existing records for this source before re-inserting
        self.conn.execute(
            "DELETE FROM prices WHERE date = ? AND source = ?",
            (day_str, source),
        )
        self.conn.executemany(
            """INSERT INTO prices (date, source, product, price, unit, category)
               VALUES (?, ?, ?, ?, ?, ?)""",
            [
                (day_str, source, p["product"], p["price"],
                 p.get("unit", ""), p.get("category", ""))
                for p in products
            ],
        )
        self.conn.commit()

    def get_today(self, day: date | None = None) -> list[dict]:
        day_str = (day or date.today()).isoformat()
        rows = self.conn.execute(
            "SELECT source, product, price, unit, category FROM prices WHERE date = ? ORDER BY product",
            (day_str,),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_history(self, product: str, days: int = 30) -> list[dict]:
        since = (date.today() - timedelta(days=days)).isoformat()
        rows = self.conn.execute(
            """SELECT date, source, price FROM prices
               WHERE product LIKE ? AND date >= ?
               ORDER BY date DESC""",
            (f"%{product}%", since),
        ).fetchall()
        return [dict(r) for r in rows]

    def close(self):
        self.conn.close()
