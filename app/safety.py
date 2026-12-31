"""Layered protection: the SQL is model output, so it is never trusted."""
import sqlite3
import time

import sqlglot
from sqlglot import exp

ALLOWED_TABLES = {"customers", "accounts", "transactions", "branches", "loans"}
BLOCKED_COLUMNS = {"email", "phone"}
ALLOWED_FUNCTIONS = {"count", "sum", "avg", "min", "max", "total", "round", "abs", "coalesce",
                     "ifnull", "nullif", "lower", "upper", "length", "substr", "strftime",
                     "date", "julianday", "like", "row_number", "rank", "dense_rank"}


class UnsafeSQL(ValueError):
    pass


def validate(sql: str) -> str:
    """Layer 1: parse, and accept exactly one read query."""
    try:
        statements = [s for s in sqlglot.parse(sql, dialect="sqlite") if s]
    except sqlglot.errors.SqlglotError as exc:
        raise UnsafeSQL(f"Could not parse SQL: {exc}") from exc
    if len(statements) != 1 or not isinstance(statements[0], (exp.Select, exp.SetOperation)):
        raise UnsafeSQL("Only a single SELECT statement is allowed.")
    return sql.strip().rstrip(";")


def _authorize(action, arg1, arg2, db_name, trigger):
    """Layer 2: SQLite asks this before touching anything. Default is deny."""
    if action == sqlite3.SQLITE_SELECT:
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_READ and arg1 in ALLOWED_TABLES and arg2 not in BLOCKED_COLUMNS:
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_FUNCTION and arg2.lower() in ALLOWED_FUNCTIONS:
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def execute(db_path: str, sql: str, max_rows: int = 100, timeout: float = 2.0) -> dict:
    """Layer 3: read-only connection, time limit and row limit."""
    sql = validate(sql)
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        con.set_authorizer(_authorize)
        deadline = time.monotonic() + timeout
        con.set_progress_handler(lambda: time.monotonic() > deadline, 1000)
        cur = con.execute(sql)
        rows = cur.fetchmany(max_rows + 1)
        return {"columns": [d[0] for d in cur.description],
                "rows": [list(r) for r in rows[:max_rows]], "truncated": len(rows) > max_rows}
    finally:
        con.close()
