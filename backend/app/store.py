"""Postgres-backed data access. Returns the same dict shapes the old
JSON store used so callers (recommender, main) didn't need to change."""
from __future__ import annotations
from datetime import date, datetime
from typing import Any
from psycopg.types.json import Json

from . import db


def _iso(d: Any) -> Any:
    if isinstance(d, (date, datetime)):
        return d.isoformat()
    return d


def _customer_row(row: dict) -> dict:
    return {
        "customer_id":  row["customer_id"],
        "name":         row["name"],
        "age":          row["age"],
        "income_band":  row.get("income_band"),
        "kyc_tier":     row.get("kyc_tier", 2),
        "jurisdiction": row.get("jurisdiction", "US"),
        "segment":      row.get("segment"),
        "aum":          float(row["aum"]) if row.get("aum") is not None else None,
        "last_review":  _iso(row.get("last_review")),
        "advisor":      row.get("advisor"),
        "occupation":   row.get("occupation"),
        "city":         row.get("city"),
        "client_since": _iso(row.get("client_since")),
        "holdings":     [],  # filled separately
    }


class Store:
    """Thin facade over Postgres. Methods return the same shapes as before."""

    # ---------- Customers ----------

    def list_customers(self) -> list[dict]:
        rows = db.fetch_all("SELECT * FROM customers ORDER BY aum DESC NULLS LAST, name")
        ids = [r["customer_id"] for r in rows]
        holdings_by_cust = self._holdings_for(ids)
        out = []
        for r in rows:
            c = _customer_row(r)
            c["holdings"] = holdings_by_cust.get(c["customer_id"], [])
            out.append(c)
        return out

    def get_customer(self, cid: str) -> dict | None:
        row = db.fetch_one("SELECT * FROM customers WHERE customer_id=%s", (cid,))
        if not row:
            return None
        c = _customer_row(row)
        c["holdings"] = self._holdings_for([cid]).get(cid, [])
        return c

    def _holdings_for(self, ids: list[str]) -> dict[str, list[dict]]:
        if not ids:
            return {}
        rows = db.fetch_all(
            "SELECT customer_id, asset_class, value, label FROM holdings "
            "WHERE customer_id = ANY(%s) ORDER BY value DESC",
            (ids,),
        )
        out: dict[str, list[dict]] = {}
        for r in rows:
            out.setdefault(r["customer_id"], []).append({
                "asset_class": r["asset_class"],
                "value": float(r["value"]),
                "label": r["label"],
            })
        return out

    # ---------- Transactions ----------

    def get_transactions(self, cid: str) -> list[dict]:
        rows = db.fetch_all(
            "SELECT transaction_id, customer_id, txn_date, amount, currency, merchant, "
            "category, subcategory, is_recurring, channel "
            "FROM transactions WHERE customer_id=%s ORDER BY txn_date DESC",
            (cid,),
        )
        return [{
            "transaction_id": r["transaction_id"],
            "customer_id":    r["customer_id"],
            "date":           r["txn_date"].isoformat(),
            "amount":         float(r["amount"]),
            "currency":       r["currency"],
            "merchant":       r["merchant"],
            "category":       r["category"],
            "subcategory":    r["subcategory"],
            "is_recurring":   r["is_recurring"],
            "channel":        r["channel"],
        } for r in rows]

    def transaction_count(self, cid: str) -> int:
        row = db.fetch_one("SELECT COUNT(*) AS n FROM transactions WHERE customer_id=%s", (cid,))
        return (row or {}).get("n", 0)

    # ---------- Q&A ----------

    def get_qa(self, cid: str) -> dict | None:
        row = db.fetch_one(
            "SELECT customer_id, captured_at, responses FROM qa_sets WHERE customer_id=%s",
            (cid,),
        )
        if not row:
            return None
        return {
            "customer_id": row["customer_id"],
            "captured_at": row["captured_at"].isoformat(),
            "responses":   row["responses"],
        }

    def has_qa(self, cid: str) -> bool:
        row = db.fetch_one("SELECT 1 FROM qa_sets WHERE customer_id=%s", (cid,))
        return row is not None

    # ---------- Products ----------

    def get_products(self) -> list[dict]:
        rows = db.fetch_all("SELECT * FROM products ORDER BY product_id")
        return [{
            "product_id":           r["product_id"],
            "name":                 r["name"],
            "type":                 r["type"],
            "asset_class":          r["asset_class"],
            "risk_rating":          r["risk_rating"],
            "expected_return_band": [float(x) for x in (r["expected_return_band"] or [])],
            "lock_in_years":        float(r["lock_in_years"]) if r["lock_in_years"] is not None else 0,
            "min_ticket_size":      float(r["min_ticket_size"]) if r["min_ticket_size"] is not None else 0,
            "tax_treatment":        r["tax_treatment"],
            "target_persona":       r["target_persona"] or [],
            "regulatory_tags":      r["regulatory_tags"] or [],
            "description":          r["description"],
        } for r in rows]

    # ---------- Audit / Feedback ----------

    def log_audit(self, entry: dict) -> None:
        db.execute(
            "INSERT INTO audit_log (customer_id, generated_at, model, n_recommendations, "
            "n_filtered, payload) VALUES (%s,%s,%s,%s,%s,%s)",
            (entry.get("customer_id"), entry.get("generated_at"), entry.get("model"),
             entry.get("n_recommendations"), entry.get("n_filtered"), Json(entry)),
        )

    def list_audit(self, limit: int = 200) -> list[dict]:
        rows = db.fetch_all(
            "SELECT customer_id, generated_at, model, n_recommendations, n_filtered, created_at "
            "FROM audit_log ORDER BY created_at DESC LIMIT %s", (limit,),
        )
        return [{
            "customer_id":       r["customer_id"],
            "generated_at":      r["generated_at"].isoformat() if r["generated_at"] else None,
            "model":             r["model"],
            "n_recommendations": r["n_recommendations"],
            "n_filtered":        r["n_filtered"],
            "created_at":        r["created_at"].isoformat(),
        } for r in rows]

    def log_feedback(self, entry: dict) -> None:
        db.execute(
            "INSERT INTO feedback (customer_id, product_id, action, reason) VALUES (%s,%s,%s,%s)",
            (entry["customer_id"], entry["product_id"], entry["action"], entry.get("reason")),
        )

    def list_feedback(self, limit: int = 500) -> list[dict]:
        rows = db.fetch_all(
            "SELECT customer_id, product_id, action, reason, created_at "
            "FROM feedback ORDER BY created_at DESC LIMIT %s", (limit,),
        )
        return [{
            "customer_id": r["customer_id"], "product_id": r["product_id"],
            "action": r["action"], "reason": r["reason"],
            "timestamp": r["created_at"].isoformat(),
        } for r in rows]


    # ---------- Appointments ----------

    def appointments_in_range(self, banker_id: str, start_iso: str, end_iso: str) -> list[dict]:
        """Banker's appointments scheduled in [start, end), with customer summary joined."""
        rows = db.fetch_all(
            """
            SELECT a.appointment_id, a.banker_id, a.customer_id, a.title, a.scheduled_at,
                   a.duration_min, a.type, a.medium, a.location, a.agenda, a.status, a.notes,
                   c.name AS c_name, c.segment AS c_segment, c.aum AS c_aum,
                   c.city AS c_city, c.kyc_tier AS c_kyc_tier
            FROM appointments a
            LEFT JOIN customers c ON c.customer_id = a.customer_id
            WHERE a.banker_id = %s
              AND a.scheduled_at >= %s
              AND a.scheduled_at <  %s
            ORDER BY a.scheduled_at ASC
            """,
            (banker_id, start_iso, end_iso),
        )
        out = []
        for r in rows:
            customer = None
            if r["customer_id"]:
                customer = {
                    "customer_id": r["customer_id"],
                    "name":        r["c_name"],
                    "segment":     r["c_segment"],
                    "aum":         float(r["c_aum"]) if r["c_aum"] is not None else None,
                    "city":        r["c_city"],
                    "kyc_tier":    r["c_kyc_tier"],
                }
            out.append({
                "appointment_id": r["appointment_id"],
                "banker_id":      r["banker_id"],
                "customer_id":    r["customer_id"],
                "title":          r["title"],
                "scheduled_at":   r["scheduled_at"].isoformat(),
                "duration_min":   r["duration_min"],
                "type":           r["type"],
                "medium":         r["medium"],
                "location":       r["location"],
                "agenda":         r["agenda"],
                "status":         r["status"],
                "notes":          r["notes"],
                "customer":       customer,
            })
        return out

    def banker_book_summary(self, banker_id: str) -> dict:
        """KPIs for the banker's dashboard."""
        # All clients (in this v0 every customer belongs to the only banker; we still scope by banker_id later)
        rows = db.fetch_all(
            "SELECT COUNT(*) AS n, COALESCE(SUM(aum),0) AS aum FROM customers"
        )
        total = rows[0] if rows else {"n": 0, "aum": 0}

        feedback_30d = db.fetch_one(
            "SELECT COUNT(*) AS n FROM feedback WHERE created_at >= NOW() - INTERVAL '30 days'"
        ) or {"n": 0}

        recs_30d = db.fetch_one(
            "SELECT COUNT(*) AS n FROM audit_log WHERE created_at >= NOW() - INTERVAL '30 days'"
        ) or {"n": 0}

        return {
            "clients_total":         total["n"],
            "aum_total":             float(total["aum"]),
            "recommendations_30d":   recs_30d["n"],
            "feedback_30d":          feedback_30d["n"],
        }


store = Store()
