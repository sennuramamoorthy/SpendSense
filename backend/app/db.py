"""Postgres connection pool. Sync psycopg3 — fine here because the
hot path is dominated by LLM latency, not DB calls."""
from __future__ import annotations
import os
from contextlib import contextmanager
from psycopg_pool import ConnectionPool
from psycopg.rows import dict_row
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://spendsense:spendsense@localhost:5432/spendsense",
)

# Open=False so we can attempt connection lazily and surface a nicer error.
pool = ConnectionPool(DATABASE_URL, min_size=1, max_size=8, open=False, kwargs={"row_factory": dict_row})


def open_pool():
    """Open the pool if it isn't already. Idempotent."""
    try:
        pool.open(wait=True, timeout=30.0)
    except RuntimeError:
        # Already open
        pass


def close_pool():
    if not pool.closed:
        pool.close()


def apply_schema(schema_path: str | None = None) -> None:
    """Run schema.sql. Safe to call repeatedly: every statement is CREATE … IF NOT EXISTS."""
    from pathlib import Path
    if schema_path is None:
        schema_path = str(Path(__file__).resolve().parents[1] / "db" / "schema.sql")
    with open(schema_path) as f:
        ddl = f.read()
    with conn() as c, c.cursor() as cur:
        cur.execute(ddl)


@contextmanager
def conn():
    with pool.connection() as c:
        yield c


def execute(sql: str, params: tuple | list | None = None):
    with conn() as c, c.cursor() as cur:
        cur.execute(sql, params or ())
        return cur.rowcount


def fetch_all(sql: str, params: tuple | list | None = None) -> list[dict]:
    with conn() as c, c.cursor() as cur:
        cur.execute(sql, params or ())
        return list(cur.fetchall())


def fetch_one(sql: str, params: tuple | list | None = None) -> dict | None:
    with conn() as c, c.cursor() as cur:
        cur.execute(sql, params or ())
        row = cur.fetchone()
        return dict(row) if row else None
