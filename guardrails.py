"""The safety layer. Generated SQL is untrusted, so two independent layers check it:

1. validate(): parses the SQL; only one SELECT on allowed tables passes.
2. run_query(): opens the file read-only, and SQLite itself is told to refuse
   anything but reading allowed tables. Time, row and value-size limits apply.

Layer 2 does not rely on layer 1 having understood the SQL correctly.
"""
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path

import sqlglot
from sqlglot import exp

ALLOWED_TABLES = frozenset({"customers", "products", "orders", "order_items", "reviews"})
MAX_ROWS = 200
MAX_SECONDS = 3.0
MAX_VALUE_BYTES = 1_000_000
BLOCKED_FUNCTIONS = {"load_extension", "readfile", "writefile", "edit", "fts3_tokenizer"}


class GuardrailError(Exception):
    """The query was refused."""


@dataclass
class Result:
    columns: list[str]
    rows: list[tuple]
    truncated: bool


def validate(sql: str) -> None:
    try:
        statements = [s for s in sqlglot.parse(sql, read="sqlite") if s is not None]
    except sqlglot.errors.SqlglotError as e:
        raise GuardrailError(f"could not parse the SQL: {e}") from e
    if len(statements) != 1:
        raise GuardrailError("exactly one statement is allowed")
    tree = statements[0]
    if not isinstance(tree, (exp.Select, exp.SetOperation)):
        raise GuardrailError("only SELECT queries are allowed")
    if tree.find(exp.Insert, exp.Update, exp.Delete, exp.Create, exp.Drop, exp.Command, exp.Into):
        raise GuardrailError("only SELECT queries are allowed")
    ctes = {c.alias.lower() for c in tree.find_all(exp.CTE)}
    for table in tree.find_all(exp.Table):
        if not isinstance(table.this, exp.Identifier):
            raise GuardrailError("table functions are not allowed")
        if table.db and table.db.lower() != "main":
            raise GuardrailError(f"database {table.db!r} is not allowed")
        if table.name.lower() not in ALLOWED_TABLES | ctes:
            raise GuardrailError(f"table {table.name!r} is not allowed")


def connect(db_path) -> sqlite3.Connection:
    con = sqlite3.connect(f"{Path(db_path).resolve().as_uri()}?mode=ro", uri=True)
    con.execute("PRAGMA query_only = ON")
    con.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, MAX_VALUE_BYTES)
    real_tables = {r[0].lower() for r in con.execute("SELECT name FROM sqlite_master")}

    def authorize(action, arg1, arg2, _db, _trigger):
        ok = False
        if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_RECURSIVE):
            ok = True
        elif action == sqlite3.SQLITE_READ:
            table = (arg1 or "").lower()
            # SQLite also reports CTEs here, with no column; they are not real tables.
            is_cte = not arg2 and table not in real_tables and not table.startswith(("sqlite_", "pragma_"))
            ok = table in ALLOWED_TABLES or is_cte
        elif action == sqlite3.SQLITE_FUNCTION:
            ok = (arg2 or "").lower() not in BLOCKED_FUNCTIONS
        return sqlite3.SQLITE_OK if ok else sqlite3.SQLITE_DENY

    con.set_authorizer(authorize)
    return con


def run_query(sql: str, db_path) -> Result:
    """Run SQL under the database-level limits. Call validate() first."""
    con = connect(db_path)
    try:
        deadline = time.monotonic() + MAX_SECONDS
        con.set_progress_handler(lambda: time.monotonic() > deadline, 1000)
        try:
            cur = con.execute(sql)
            rows = cur.fetchmany(MAX_ROWS + 1)
        except sqlite3.Error as e:
            if "interrupted" in str(e):
                raise GuardrailError(f"query took longer than {MAX_SECONDS:g} seconds") from e
            if "prohibited" in str(e) or "not authorized" in str(e):
                raise GuardrailError(f"refused by the database: {e}") from e
            raise
        return Result([c[0] for c in cur.description or []], rows[:MAX_ROWS], len(rows) > MAX_ROWS)
    finally:
        con.close()


def safe_query(sql: str, db_path) -> Result:
    validate(sql)
    return run_query(sql, db_path)
