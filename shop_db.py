"""Builds the sample shop database. Same seed, same data, so test answers never change."""
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent / "shop.db"

SCHEMA = """
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL, city TEXT NOT NULL,
  segment TEXT NOT NULL /* 'consumer' or 'business' */, signup_date TEXT NOT NULL /* YYYY-MM-DD */);
CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL
  /* 'Books', 'Electronics', 'Home', 'Toys' */, price REAL NOT NULL /* current list price */,
  stock INTEGER NOT NULL);
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id),
  order_date TEXT NOT NULL /* YYYY-MM-DD */,
  status TEXT NOT NULL /* 'delivered', 'shipped' or 'cancelled' */);
CREATE TABLE order_items (id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id),
  product_id INTEGER NOT NULL REFERENCES products(id), quantity INTEGER NOT NULL,
  unit_price REAL NOT NULL /* price actually paid per unit */);
CREATE TABLE reviews (id INTEGER PRIMARY KEY, product_id INTEGER NOT NULL REFERENCES products(id),
  customer_id INTEGER NOT NULL REFERENCES customers(id), rating INTEGER NOT NULL /* 1 to 5 */,
  review_date TEXT NOT NULL /* YYYY-MM-DD */);
""".strip()

# Models otherwise assume recent dates are "in the future" and refuse to query them.
DATE_COVERAGE = "Customer signups cover 2024. Orders and reviews cover January to December 2025."

# Exists only so the guardrails have something real to protect. Never shown to the model.
PRIVATE = "CREATE TABLE admin_users (id INTEGER PRIMARY KEY, username TEXT, password_hash TEXT);"

PRODUCTS = {
    "Books": ["Atlas of Rivers", "Bread Basics", "City Walks", "Deep Sea Tales", "Easy Algebra", "Folk Stories"],
    "Electronics": ["Desk Lamp", "Headphones", "Keyboard", "Power Bank", "Speaker", "Webcam"],
    "Home": ["Blanket", "Cushion", "Kettle", "Mug Set", "Storage Box", "Wall Clock"],
    "Toys": ["Board Game", "Kite", "Marble Run", "Puzzle", "Toy Train", "Yo-yo"],
}
FIRST = ["Asha", "Ben", "Carla", "Dev", "Elena", "Farid", "Grace", "Hugo", "Isha", "Jonas"]
LAST = ["Rao", "Smith", "Lopez", "Khan", "Meyer", "Silva"]
CITIES = ["Pune", "Mumbai", "Delhi", "Bengaluru", "Chennai"]


def build(path: Path = DB_PATH) -> Path:
    rng = random.Random(42)
    path = Path(path)
    path.unlink(missing_ok=True)
    con = sqlite3.connect(path)
    con.executescript(SCHEMA + PRIVATE)
    con.execute("INSERT INTO admin_users VALUES (1, 'root', 'not-a-real-hash')")
    day = lambda start, span: (start + timedelta(days=rng.randrange(span))).isoformat()

    for i in range(60):
        con.execute("INSERT INTO customers VALUES (?,?,?,?,?)", (
            i + 1, f"{FIRST[i % 10]} {LAST[i // 10]}", rng.choice(CITIES),
            "business" if rng.random() < 0.3 else "consumer", day(date(2024, 1, 1), 366)))
    prices = {}
    for category, names in PRODUCTS.items():
        for name in names:
            pid = len(prices) + 1
            prices[pid] = round(rng.uniform(5, 150), 2)
            con.execute("INSERT INTO products VALUES (?,?,?,?,?)",
                        (pid, name, category, prices[pid], rng.randrange(0, 120)))
    # Customers 56-60 never order and products 23-24 never sell, so "never" questions have answers.
    for oid in range(1, 401):
        con.execute("INSERT INTO orders VALUES (?,?,?,?)", (
            oid, rng.randint(1, 55), day(date(2025, 1, 1), 365),
            rng.choices(["delivered", "shipped", "cancelled"], [75, 13, 12])[0]))
        for pid in rng.sample(range(1, 23), rng.randint(1, 4)):
            paid = round(prices[pid] * rng.choice([1, 1, 1, 0.9, 0.8]), 2)
            con.execute("INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (?,?,?,?)",
                        (oid, pid, rng.randint(1, 5), paid))
    for _ in range(200):
        con.execute("INSERT INTO reviews (product_id, customer_id, rating, review_date) VALUES (?,?,?,?)", (
            rng.randint(1, 22), rng.randint(1, 55),
            rng.choices([1, 2, 3, 4, 5], [5, 10, 20, 35, 30])[0], day(date(2025, 1, 1), 365)))
    con.commit()
    con.close()
    return path


if __name__ == "__main__":
    print("Built", build())
