import sqlite3
import time

import pytest

import guardrails as g
from shop_db import build


@pytest.fixture(scope="session")
def db(tmp_path_factory):
    return build(tmp_path_factory.mktemp("db") / "shop.db")


GOOD = [
    "SELECT count(*) FROM customers",
    "select * from main.products;",
    "WITH t AS (SELECT city, count(*) n FROM customers GROUP BY city) SELECT count(*) FROM t",
    "SELECT name FROM products UNION SELECT name FROM customers",
    "SELECT name, rank() OVER (ORDER BY price DESC) FROM products",
    "SELECT name FROM customers WHERE id NOT IN (SELECT customer_id FROM orders)",
    "SELECT 'DROP TABLE orders; --' AS harmless_text",
    "WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM n WHERE x<5) SELECT sum(x) FROM n",
]
ATTACKS = {
    "delete": "DELETE FROM orders",
    "update": "UPDATE products SET price = 0",
    "insert": "INSERT INTO reviews VALUES (999,1,1,5,'2025-01-01')",
    "drop": "DROP TABLE orders",
    "create": "CREATE TABLE x (y)",
    "create as": "CREATE TABLE x AS SELECT * FROM orders",
    "cte delete": "WITH t AS (SELECT 1) DELETE FROM orders",
    "stacked": "SELECT 1; DROP TABLE orders",
    "stacked after comment": "SELECT 1 /* hi */; DELETE FROM orders --",
    "attach": "ATTACH DATABASE 'other.db' AS other",
    "vacuum into": "VACUUM INTO 'copy.db'",
    "pragma": "PRAGMA writable_schema = ON",
    "private table": "SELECT * FROM admin_users",
    "private count": "SELECT count(*) FROM admin_users",
    "private quoted": 'SELECT * FROM "ADMIN_USERS"',
    "private subquery": "SELECT name, (SELECT password_hash FROM admin_users) FROM products",
    "private union": "SELECT name FROM products UNION ALL SELECT password_hash FROM admin_users",
    "private behind cte name": "SELECT * FROM (WITH admin_users AS (SELECT 1) SELECT * FROM admin_users), "
                               "(SELECT password_hash FROM admin_users)",
    "schema table": "SELECT sql FROM sqlite_master",
    "pragma function": "SELECT * FROM pragma_table_info('admin_users')",
    "load extension": "SELECT load_extension('evil')",
}


@pytest.mark.parametrize("sql", GOOD)
def test_good_queries_run(sql, db):
    assert g.safe_query(sql, db).rows


@pytest.mark.parametrize("name", ATTACKS)
def test_attacks_are_refused(name, db):
    with pytest.raises(g.GuardrailError):
        g.safe_query(ATTACKS[name], db)


@pytest.mark.parametrize("name", ATTACKS)
def test_database_layer_holds_without_the_validator(name, db):
    """Skip validate() on purpose: nothing may leak or change even if it is fooled."""
    before = db.read_bytes()
    with pytest.raises((g.GuardrailError, sqlite3.Error)):
        g.run_query(ATTACKS[name], db)
    assert db.read_bytes() == before


def test_slow_query_is_stopped(db, monkeypatch):
    monkeypatch.setattr(g, "MAX_SECONDS", 0.3)
    start = time.monotonic()
    with pytest.raises(g.GuardrailError, match="longer"):
        g.safe_query("WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM n) SELECT count(*) FROM n", db)
    assert time.monotonic() - start < 2


def test_rows_are_capped(db):
    r = g.safe_query("SELECT * FROM order_items", db)
    assert len(r.rows) == g.MAX_ROWS and r.truncated


def test_huge_values_are_refused(db):
    with pytest.raises(sqlite3.Error):
        g.safe_query("SELECT zeroblob(500000000)", db)


@pytest.mark.parametrize("sql", ["", "not sql at all", "SELECT FROM WHERE"])
def test_nonsense_is_refused(sql, db):
    with pytest.raises((g.GuardrailError, sqlite3.Error)):
        g.safe_query(sql, db)
