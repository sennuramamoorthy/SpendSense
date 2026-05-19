"""Idempotent DB seeder: reads JSON in ./data and loads into Postgres.
Safe to re-run — uses ON CONFLICT clauses or TRUNCATE+insert when --reset is passed.

Run inside the backend env:
    python -m app.seed_db          # insert if empty (idempotent on each row)
    python -m app.seed_db --reset  # wipe and reload
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

from . import db, data_gen, auth

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def ensure_data_files():
    """Generate seed JSON if not present."""
    needed = ["customers.json", "transactions.json", "qa.json", "products.json"]
    if not all((DATA_DIR / n).exists() for n in needed):
        data_gen.build_seed()


def is_empty() -> bool:
    row = db.fetch_one("SELECT COUNT(*) AS n FROM customers")
    return (row or {}).get("n", 0) == 0


def reset_all():
    db.execute(
        """
        TRUNCATE TABLE appointments, bankers, feedback, audit_log, holdings,
                       transactions, qa_sets, products, customers
        RESTART IDENTITY CASCADE
        """
    )


def load_customers(customers: list[dict]):
    sql = """
        INSERT INTO customers (customer_id, name, age, income_band, kyc_tier, jurisdiction,
                               segment, aum, last_review, advisor, occupation, city, client_since)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT (customer_id) DO UPDATE SET
            name=EXCLUDED.name, age=EXCLUDED.age, income_band=EXCLUDED.income_band,
            kyc_tier=EXCLUDED.kyc_tier, jurisdiction=EXCLUDED.jurisdiction,
            segment=EXCLUDED.segment, aum=EXCLUDED.aum, last_review=EXCLUDED.last_review,
            advisor=EXCLUDED.advisor, occupation=EXCLUDED.occupation, city=EXCLUDED.city,
            client_since=EXCLUDED.client_since
    """
    holdings_sql = """
        INSERT INTO holdings (customer_id, asset_class, value, label) VALUES (%s,%s,%s,%s)
    """
    with db.conn() as c, c.cursor() as cur:
        for cust in customers:
            cur.execute(sql, (
                cust["customer_id"], cust["name"], cust["age"], cust.get("income_band"),
                cust.get("kyc_tier", 2), cust.get("jurisdiction", "US"),
                cust.get("segment"), cust.get("aum"), cust.get("last_review"),
                cust.get("advisor"), cust.get("occupation"), cust.get("city"),
                cust.get("client_since"),
            ))
            # Holdings: replace all for this customer
            cur.execute("DELETE FROM holdings WHERE customer_id=%s", (cust["customer_id"],))
            for h in cust.get("holdings", []):
                cur.execute(holdings_sql, (cust["customer_id"], h["asset_class"], h["value"], h.get("label")))


def load_transactions(txns: list[dict]):
    sql = """
        INSERT INTO transactions (transaction_id, customer_id, txn_date, amount, currency,
                                  merchant, category, subcategory, is_recurring, channel)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT (transaction_id) DO NOTHING
    """
    with db.conn() as c, c.cursor() as cur:
        cur.executemany(sql, [
            (t["transaction_id"], t["customer_id"], t["date"], t["amount"], t.get("currency", "USD"),
             t.get("merchant"), t.get("category"), t.get("subcategory"),
             t.get("is_recurring", False), t.get("channel"))
            for t in txns
        ])


def load_qa(qa_sets: list[dict]):
    from psycopg.types.json import Json
    sql = """
        INSERT INTO qa_sets (customer_id, captured_at, responses) VALUES (%s,%s,%s)
        ON CONFLICT (customer_id) DO UPDATE
            SET captured_at=EXCLUDED.captured_at, responses=EXCLUDED.responses
    """
    with db.conn() as c, c.cursor() as cur:
        for q in qa_sets:
            cur.execute(sql, (q["customer_id"], q["captured_at"], Json(q["responses"])))


def load_products(products: list[dict]):
    sql = """
        INSERT INTO products (product_id, name, type, asset_class, risk_rating,
                              expected_return_band, lock_in_years, min_ticket_size,
                              tax_treatment, target_persona, regulatory_tags, description)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT (product_id) DO UPDATE SET
            name=EXCLUDED.name, type=EXCLUDED.type, asset_class=EXCLUDED.asset_class,
            risk_rating=EXCLUDED.risk_rating, expected_return_band=EXCLUDED.expected_return_band,
            lock_in_years=EXCLUDED.lock_in_years, min_ticket_size=EXCLUDED.min_ticket_size,
            tax_treatment=EXCLUDED.tax_treatment, target_persona=EXCLUDED.target_persona,
            regulatory_tags=EXCLUDED.regulatory_tags, description=EXCLUDED.description
    """
    with db.conn() as c, c.cursor() as cur:
        for p in products:
            cur.execute(sql, (
                p["product_id"], p["name"], p["type"], p["asset_class"], p["risk_rating"],
                p["expected_return_band"], p["lock_in_years"], p["min_ticket_size"],
                p["tax_treatment"], p["target_persona"], p["regulatory_tags"], p["description"],
            ))


def load_bankers(bankers: list[dict]):
    """Insert bankers, hashing their seed password on first insert.
    On re-seed (without --reset), keep the existing password_hash so a banker
    who has changed their password isn't reset back to the seed value.
    """
    insert_sql = """
        INSERT INTO bankers (banker_id, email, name, title, location, avatar_color, password_hash)
        VALUES (%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT (banker_id) DO UPDATE SET
            email=EXCLUDED.email, name=EXCLUDED.name, title=EXCLUDED.title,
            location=EXCLUDED.location, avatar_color=EXCLUDED.avatar_color
    """
    with db.conn() as c, c.cursor() as cur:
        for b in bankers:
            cur.execute(insert_sql, (
                b["banker_id"], b["email"], b["name"], b.get("title"),
                b.get("location"), b.get("avatar_color"),
                auth.hash_password(b["password"]),
            ))


def load_appointments(appts: list[dict]):
    sql = """
        INSERT INTO appointments (banker_id, customer_id, title, scheduled_at, duration_min,
                                  type, medium, location, agenda, status)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """
    with db.conn() as c, c.cursor() as cur:
        # On re-seed without --reset, avoid duplicating: clear today/+/-1 first for that banker.
        # Simpler: only insert if there are 0 rows for this banker.
        bankers = {a["banker_id"] for a in appts}
        for bid in bankers:
            n = db.fetch_one("SELECT COUNT(*) AS n FROM appointments WHERE banker_id=%s", (bid,))["n"]
            if n > 0:
                continue
            for a in [x for x in appts if x["banker_id"] == bid]:
                cur.execute(sql, (
                    a["banker_id"], a.get("customer_id"), a["title"], a["scheduled_at"],
                    a["duration_min"], a.get("type"), a.get("medium"), a.get("location"),
                    a.get("agenda"), a.get("status", "scheduled"),
                ))


def run(reset: bool = False):
    db.open_pool()
    ensure_data_files()

    if reset:
        print("Resetting all tables…")
        reset_all()

    customers = json.loads((DATA_DIR / "customers.json").read_text())
    txns      = json.loads((DATA_DIR / "transactions.json").read_text())
    qa_sets   = json.loads((DATA_DIR / "qa.json").read_text())
    products  = json.loads((DATA_DIR / "products.json").read_text())
    bankers   = json.loads((DATA_DIR / "bankers.json").read_text())
    appts     = json.loads((DATA_DIR / "appointments.json").read_text())

    load_customers(customers)
    load_products(products)
    load_transactions(txns)
    load_qa(qa_sets)
    load_bankers(bankers)
    load_appointments(appts)

    summary = {
        "customers":     db.fetch_one("SELECT COUNT(*) AS n FROM customers")["n"],
        "transactions":  db.fetch_one("SELECT COUNT(*) AS n FROM transactions")["n"],
        "qa_sets":       db.fetch_one("SELECT COUNT(*) AS n FROM qa_sets")["n"],
        "products":      db.fetch_one("SELECT COUNT(*) AS n FROM products")["n"],
        "holdings":      db.fetch_one("SELECT COUNT(*) AS n FROM holdings")["n"],
        "bankers":       db.fetch_one("SELECT COUNT(*) AS n FROM bankers")["n"],
        "appointments":  db.fetch_one("SELECT COUNT(*) AS n FROM appointments")["n"],
    }
    print("Seed complete:", summary)
    return summary


def main(argv: list[str] | None = None):
    p = argparse.ArgumentParser()
    p.add_argument("--reset", action="store_true", help="TRUNCATE all tables before loading")
    args = p.parse_args(argv)
    run(reset=args.reset)


if __name__ == "__main__":
    main(sys.argv[1:])
