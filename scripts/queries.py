#!/usr/bin/env python3
"""Run aggregation queries against the SQLite database and export CSV outputs."""
from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

DATA_DIR = Path("data")
DB_PATH = DATA_DIR / "ecommerce.sqlite3"
CUSTOMER_CSV = DATA_DIR / "customer_aggregates.csv"
PRODUCT_CSV = DATA_DIR / "product_performance.csv"

CUSTOMER_AGG_SQL = """
-- customer_aggregates
SELECT

  c.customer_id,

  c.name,

  c.email,

  COUNT(DISTINCT o.order_id) AS num_orders,

  COALESCE(SUM(oi.quantity * oi.item_price), 0) AS total_spent,

  CASE WHEN COUNT(DISTINCT o.order_id) = 0 THEN 0 ELSE ROUND(COALESCE(SUM(oi.quantity * oi.item_price),0) * 1.0 / COUNT(DISTINCT o.order_id), 2) END AS avg_order_value,

  (SELECT p.category

   FROM order_items oi2

   JOIN orders o2 ON o2.order_id = oi2.order_id

   JOIN products p ON p.product_id = oi2.product_id

   WHERE o2.customer_id = c.customer_id

   GROUP BY p.category

   ORDER BY SUM(oi2.quantity) DESC

   LIMIT 1) AS most_purchased_category,

  MAX(o.order_date) AS last_order_date

FROM customers c

LEFT JOIN orders o ON o.customer_id = c.customer_id

LEFT JOIN order_items oi ON oi.order_id = o.order_id

GROUP BY c.customer_id, c.name, c.email

ORDER BY total_spent DESC;
"""

PRODUCT_PERFORMANCE_SQL = """
SELECT
  p.product_id,
  p.name,
  p.category,
  COALESCE(SUM(oi.quantity), 0) AS units_sold,
  COALESCE(SUM(oi.quantity * oi.item_price), 0) AS revenue,
  ROUND(COALESCE(AVG(r.rating), 0), 2) AS avg_rating,
  COUNT(r.review_id) AS review_count,
  MAX(r.review_date) AS last_review_date
FROM products p
LEFT JOIN order_items oi ON oi.product_id = p.product_id
LEFT JOIN reviews r ON r.product_id = p.product_id
GROUP BY p.product_id, p.name, p.category
ORDER BY revenue DESC, units_sold DESC;
"""


def write_query_to_csv(conn: sqlite3.Connection, sql: str, output_path: Path) -> int:
    cursor = conn.execute(sql)
    rows = cursor.fetchall()
    headers = [column[0] for column in cursor.description]
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)
    return len(rows)


def main() -> None:
    if not DB_PATH.exists():
        raise SystemExit(f"Database not found at {DB_PATH}. Run ingestion first.")
    conn = sqlite3.connect(DB_PATH)
    try:
        customer_rows = write_query_to_csv(conn, CUSTOMER_AGG_SQL, CUSTOMER_CSV)
        product_rows = write_query_to_csv(conn, PRODUCT_PERFORMANCE_SQL, PRODUCT_CSV)
    finally:
        conn.close()
    print(f"Wrote {customer_rows} rows to {CUSTOMER_CSV}.")
    print(f"Wrote {product_rows} rows to {PRODUCT_CSV}.")


if __name__ == "__main__":
    main()
