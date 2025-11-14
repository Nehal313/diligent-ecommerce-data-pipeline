#!/usr/bin/env python3
"""Generate deterministic synthetic e-commerce datasets.

Usage:
    python scripts/generate_data.py --rows 500
"""
from __future__ import annotations

import argparse
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple

from faker import Faker

DATA_DIR = Path("data")
DEFAULT_ORDERS = 500
DEFAULT_CUSTOMERS = 200
DEFAULT_PRODUCTS = 100
MAX_ORDER_ITEMS = 5
RANDOM_SEED = 42


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate synthetic e-commerce CSV data.")
    parser.add_argument(
        "--rows",
        type=int,
        default=DEFAULT_ORDERS,
        help="Approximate number of orders to generate (default: 500)",
    )
    return parser.parse_args()


def make_data_dir() -> None:
    DATA_DIR.mkdir(exist_ok=True)


def price() -> float:
    return round(random.uniform(5.0, 500.0), 2)


def random_date(start: datetime, end: datetime) -> datetime:
    delta = end - start
    offset = random.randint(0, delta.days)
    date = start + timedelta(days=offset)
    return date


def write_csv(path: Path, header: List[str], rows: List[Tuple]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def generate_customers(fake: Faker) -> List[Dict]:
    customers = []
    for cid in range(1, DEFAULT_CUSTOMERS + 1):
        name = fake.name()
        email = f"customer{cid}@example.com"
        signup_date = fake.date_between(start_date="-730d", end_date="today").isoformat()
        customers.append(
            {
                "customer_id": cid,
                "name": name,
                "email": email,
                "signup_date": signup_date,
            }
        )
    return customers


def generate_products(fake: Faker) -> List[Dict]:
    categories = [
        "Electronics",
        "Home",
        "Outdoors",
        "Beauty",
        "Clothing",
        "Sports",
        "Grocery",
        "Books",
        "Toys",
        "Automotive",
    ]
    products = []
    for pid in range(1, DEFAULT_PRODUCTS + 1):
        category = random.choice(categories)
        name = f"{category} {fake.unique.word().title()} {pid}"
        products.append(
            {
                "product_id": pid,
                "name": name,
                "category": category,
                "price": price(),
                "stock": random.randint(10, 500),
            }
        )
    fake.unique.clear()
    return products


def generate_orders(
    fake: Faker,
    customers: List[Dict],
    products: List[Dict],
    target_orders: int,
) -> Tuple[List[Dict], List[Dict]]:
    orders = []
    order_items = []
    start = datetime.utcnow() - timedelta(days=730)
    end = datetime.utcnow()
    order_item_id = 1

    for order_id in range(1, target_orders + 1):
        customer = random.choice(customers)
        customer_signup = datetime.fromisoformat(customer["signup_date"])
        order_date = random_date(max(customer_signup, start), end)
        num_items = random.randint(1, MAX_ORDER_ITEMS)
        items = random.sample(products, k=min(num_items, len(products)))
        total_amount = 0.0

        for product in items:
            quantity = random.randint(1, 3)
            base_price = product["price"]
            item_price = round(base_price * random.uniform(0.9, 1.1), 2)
            total_amount += quantity * item_price
            order_items.append(
                {
                    "order_item_id": order_item_id,
                    "order_id": order_id,
                    "product_id": product["product_id"],
                    "quantity": quantity,
                    "item_price": item_price,
                }
            )
            order_item_id += 1

        orders.append(
            {
                "order_id": order_id,
                "customer_id": customer["customer_id"],
                "order_date": order_date.isoformat(),
                "total_amount": round(total_amount, 2),
            }
        )

    return orders, order_items


def generate_reviews(fake: Faker, customers: List[Dict], products: List[Dict]) -> List[Dict]:
    reviews = []
    review_id = 1
    seen_pairs = set()
    start = datetime.utcnow() - timedelta(days=730)
    end = datetime.utcnow()

    for product in products:
        if random.random() < 0.6:
            reviewers = random.sample(
                customers, k=random.randint(1, min(5, len(customers)))
            )
            for customer in reviewers:
                pair = (product["product_id"], customer["customer_id"])
                if pair in seen_pairs:
                    continue
                seen_pairs.add(pair)
                review_date = random_date(start, end).isoformat()
                reviews.append(
                    {
                        "review_id": review_id,
                        "product_id": product["product_id"],
                        "customer_id": customer["customer_id"],
                        "rating": random.randint(1, 5),
                        "review_text": fake.sentence(nb_words=12),
                        "review_date": review_date,
                    }
                )
                review_id += 1
    return reviews


def main() -> None:
    args = parse_args()
    if args.rows <= 0:
        raise SystemExit("`--rows` must be a positive integer.")

    random.seed(RANDOM_SEED)
    fake = Faker()
    Faker.seed(RANDOM_SEED)

    make_data_dir()
    customers = generate_customers(fake)
    products = generate_products(fake)
    orders, order_items = generate_orders(fake, customers, products, args.rows)
    reviews = generate_reviews(fake, customers, products)

    write_csv(
        DATA_DIR / "customers.csv",
        ["customer_id", "name", "email", "signup_date"],
        [(c["customer_id"], c["name"], c["email"], c["signup_date"]) for c in customers],
    )
    write_csv(
        DATA_DIR / "products.csv",
        ["product_id", "name", "category", "price", "stock"],
        [
            (p["product_id"], p["name"], p["category"], p["price"], p["stock"])
            for p in products
        ],
    )
    write_csv(
        DATA_DIR / "orders.csv",
        ["order_id", "customer_id", "order_date", "total_amount"],
        [
            (o["order_id"], o["customer_id"], o["order_date"], o["total_amount"])
            for o in orders
        ],
    )
    write_csv(
        DATA_DIR / "order_items.csv",
        ["order_item_id", "order_id", "product_id", "quantity", "item_price"],
        [
            (
                oi["order_item_id"],
                oi["order_id"],
                oi["product_id"],
                oi["quantity"],
                oi["item_price"],
            )
            for oi in order_items
        ],
    )
    write_csv(
        DATA_DIR / "reviews.csv",
        ["review_id", "product_id", "customer_id", "rating", "review_text", "review_date"],
        [
            (
                r["review_id"],
                r["product_id"],
                r["customer_id"],
                r["rating"],
                r["review_text"],
                r["review_date"],
            )
            for r in reviews
        ],
    )
    print(
        f"Generated {len(customers)} customers, {len(products)} products, "
        f"{len(orders)} orders, {len(order_items)} order items, {len(reviews)} reviews."
    )


if __name__ == "__main__":
    main()
