import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path(__file__).resolve().parent.parent / "dataset" / "live_prices.db"


def save_live_history(product_name, results):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS live_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name TEXT NOT NULL,
                platform TEXT NOT NULL,
                price REAL NOT NULL,
                checked_at TEXT NOT NULL
            )
        """)

        checked_at = datetime.now(timezone.utc).isoformat()

        for item in results:
            price = item.get("price")
            platform = item.get("platform")

            if isinstance(price, (int, float)) and price > 0 and platform:
                conn.execute("""
                    INSERT INTO live_history
                    (product_name, platform, price, checked_at)
                    VALUES (?, ?, ?, ?)
                """, (
                    product_name.strip().lower(),
                    platform.lower(),
                    price,
                    checked_at
                ))


def read_live_history(product_name):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS live_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name TEXT NOT NULL,
                platform TEXT NOT NULL,
                price REAL NOT NULL,
                checked_at TEXT NOT NULL
            )
        """)

        rows = conn.execute("""
            SELECT platform, price, checked_at
            FROM live_history
            WHERE product_name = ?
            ORDER BY checked_at, id
        """, (product_name.strip().lower(),)).fetchall()

    return [
        {
            "platform": row[0],
            "price": row[1],
            "date": row[2]
        }
        for row in rows
    ]