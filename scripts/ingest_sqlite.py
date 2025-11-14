#!/usr/bin/env python3
"""Ingest generated CSVs into a SQLite database with strict integrity checks."""
from __future__ import annotations

import argparse
import csv
import sqlite3
import sys
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
SCHEMA_PATH = ROOT / "sql" / "schema.sql"

TABLES: Sequence[Tuple[str, Sequence[str]]] = [
    ("customers", ("customer_id", "name", "email", "signup_date")),
    ("products", ("product_id", "name", "category", "price", "stock")),
    ("orders", ("order_id", "customer_id", "order_date", "total_amount")),
    (
        "order_items",
        ("order_item_id", "order_id", "product_id", "quantity", "item_price"),
    ),
    (
        "reviews",
        ("review_id", "product_id", "customer_id", "rating", "review_text", "review_date"),
    ),
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Load CSVs into SQLite.")
    parser.add_argument(
        "--db",
        type=str,
        default="data/ecommerce.sqlite3",
        help="Path to SQLite database file (default: data/ecommerce.sqlite3)",
    )
    return parser.parse_args()


def load_schema() -> str:
    if SCHEMA_PATH.exists():
        content = SCHEMA_PATH.read_text(encoding="utf-8").strip()
        if content:
            return content
    return "PRAGMA foreign_keys = ON;"


def read_csv_rows(path: Path, columns: Sequence[str]) -> List[Tuple]:
    if not path.exists():
        raise FileNotFoundError(f"Missing required CSV: {path}")
    with path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = []
        for row in reader:
            rows.append(tuple(row[col] for col in columns))
        return rows


def convert_row(table: str, row: Tuple) -> Tuple:
    if table == "customers":
        return (int(row[0]), row[1], row[2], row[3])
    if table == "products":
        return (int(row[0]), row[1], row[2], float(row[3]), int(row[4]))
    if table == "orders":
        return (int(row[0]), int(row[1]), row[2], float(row[3]))
    if table == "order_items":
        return (int(row[0]), int(row[1]), int(row[2]), int(row[3]), float(row[4]))
    if table == "reviews":
        return (int(row[0]), int(row[1]), int(row[2]), int(row[3]), row[4], row[5])
    return row


def validate_foreign_keys(conn: sqlite3.Connection) -> None:
    checks: Dict[str, str] = {
        "orders.customer_id": """
            SELECT o.order_id, o.customer_id FROM orders o
            LEFT JOIN customers c ON c.customer_id = o.customer_id
            WHERE c.customer_id IS NULL
        """,
        "order_items.order_id": """
            SELECT oi.order_item_id, oi.order_id FROM order_items oi
            LEFT JOIN orders o ON o.order_id = oi.order_id
            WHERE o.order_id IS NULL
        """,
        "order_items.product_id": """
            SELECT oi.order_item_id, oi.product_id FROM order_items oi
            LEFT JOIN products p ON p.product_id = oi.product_id
            WHERE p.product_id IS NULL
        """,
        "reviews.product_id": """
            SELECT r.review_id, r.product_id FROM reviews r
            LEFT JOIN products p ON p.product_id = r.product_id
            WHERE p.product_id IS NULL
        """,
        "reviews.customer_id": """
            SELECT r.review_id, r.customer_id FROM reviews r
            LEFT JOIN customers c ON c.customer_id = r.customer_id
            WHERE c.customer_id IS NULL
        """,
    }
    cursor = conn.cursor()
    for name, query in checks.items():
        cursor.execute(query)
        rows = cursor.fetchall()
        if rows:
            raise RuntimeError(f"Foreign key violation on {name}: {rows[:5]}")


def create_indexes(conn: sqlite3.Connection) -> None:
    statements = [
        "CREATE INDEX IF NOT EXISTS idx_orders_customer ON orders(customer_id);",
        "CREATE INDEX IF NOT EXISTS idx_order_items_order ON order_items(order_id);",
        "CREATE INDEX IF NOT EXISTS idx_order_items_product ON order_items(product_id);",
        "CREATE INDEX IF NOT EXISTS idx_reviews_product ON reviews(product_id);",
        "CREATE INDEX IF NOT EXISTS idx_reviews_customer ON reviews(customer_id);",
    ]
    for stmt in statements:
        conn.execute(stmt)


def main() -> None:
    args = parse_args()
    db_path = Path(args.db)
    if not db_path.is_absolute():
        db_path = ROOT / db_path
    data_prefix = db_path.parent
    if not data_prefix.exists():
        raise SystemExit(f"Directory for database does not exist: {data_prefix}")

    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    schema_sql = load_schema()
    conn.executescript(schema_sql)

    summary: Dict[str, int] = {}
    try:
        conn.execute("BEGIN;")
        for table, columns in TABLES:
            csv_path = DATA_DIR / f"{table}.csv"
            rows = [convert_row(table, row) for row in read_csv_rows(csv_path, columns)]
            placeholders = ",".join(["?"] * len(columns))
            sql = f"INSERT INTO {table} ({','.join(columns)}) VALUES ({placeholders})"
            conn.executemany(sql, rows)
            summary[table] = len(rows)
        validate_foreign_keys(conn)
        conn.commit()
    except Exception as exc:  # noqa: BLE001
        conn.rollback()
        conn.close()
        raise SystemExit(f"Ingestion failed: {exc}") from exc

    create_indexes(conn)
    conn.close()

    for table, count in summary.items():
        print(f"Inserted {count} rows into {table}.")


if __name__ == "__main__":
    main()
