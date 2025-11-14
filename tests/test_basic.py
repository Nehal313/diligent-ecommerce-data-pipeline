import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "ecommerce.sqlite3"


def run_cmd(args):
    result = subprocess.run(
        [sys.executable] + args,
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def clean_data_dir():
    DATA_DIR.mkdir(exist_ok=True)
    for pattern in ("*.csv", "*.sqlite3"):
        for path in DATA_DIR.glob(pattern):
            path.unlink()


def test_full_pipeline():
    clean_data_dir()
    run_cmd(["scripts/generate_data.py", "--rows", "10"])

    required_csvs = [
        "customers.csv",
        "products.csv",
        "orders.csv",
        "order_items.csv",
        "reviews.csv",
    ]
    for name in required_csvs:
        assert (DATA_DIR / name).exists(), f"Missing generated CSV: {name}"

    run_cmd(["scripts/ingest_sqlite.py", "--db", str(DB_PATH)])

    assert DB_PATH.exists(), "Database was not created."

    with sqlite3.connect(DB_PATH) as conn:
        for table in ("customers", "products", "orders", "order_items", "reviews"):
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            assert count > 0, f"Table {table} should not be empty."

    run_cmd(["scripts/queries.py"])

    for output in ("customer_aggregates.csv", "product_performance.csv"):
        path = DATA_DIR / output
        assert path.exists(), f"Missing query output: {output}"
        with path.open("r", encoding="utf-8") as f:
            lines = f.readlines()
            assert len(lines) > 1, f"{output} should contain data rows."
