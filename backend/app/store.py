"""In-memory store backed by an Excel workbook (`backend/data/spendsense_seed.xlsx`).

Loaded once at import. Mutations (audit_log, feedback) live in module-level lists
and do NOT persist across process restarts — this is a POC.
"""
from __future__ import annotations
from datetime import date, datetime, timezone
from typing import Any

from . import data_gen
from .excel_io import read_xlsx, split_pipe

XLSX_PATH = data_gen.XLSX_PATH


def _as_str_date(v: Any) -> str | None:
    if v is None or v == "":
        return None
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    return str(v)


def _as_int(v: Any, default: int = 0) -> int:
    if v is None or v == "":
        return default
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def _as_float(v: Any) -> float | None:
    if v is None or v == "":
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _as_bool(v: Any) -> bool:
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return bool(v)
    if isinstance(v, str):
        return v.strip().lower() in ("true", "1", "yes")
    return False


class Store:
    """In-memory facade. Public method shapes match the previous Postgres store."""

    def __init__(self, xlsx_path=XLSX_PATH):
        if not xlsx_path.exists():
            print(f"[store] {xlsx_path.name} missing — generating from data_gen")
            data_gen.build_seed()
        self._reload(xlsx_path)

        # Mutable, in-memory only
        self._audit_log: list[dict] = []
        self._feedback: list[dict] = []

    # ---------- Loading ----------

    def _reload(self, xlsx_path):
        sheets = read_xlsx(xlsx_path)
        self._customers_by_id: dict[str, dict] = {}
        self._customer_order: list[str] = []
        for r in sheets.get("customers", []):
            cid = r["customer_id"]
            self._customers_by_id[cid] = {
                "customer_id":  cid,
                "name":         r["name"],
                "age":          _as_int(r.get("age")),
                "income_band":  r.get("income_band"),
                "kyc_tier":     _as_int(r.get("kyc_tier"), 2),
                "jurisdiction": r.get("jurisdiction") or "US",
                "segment":      r.get("segment"),
                "aum":          _as_float(r.get("aum")),
                "last_review":  _as_str_date(r.get("last_review")),
                "advisor":      r.get("advisor"),
                "occupation":   r.get("occupation"),
                "city":         r.get("city"),
                "client_since": _as_str_date(r.get("client_since")),
                "holdings":     [],
            }
            self._customer_order.append(cid)

        for r in sheets.get("holdings", []):
            cid = r["customer_id"]
            if cid in self._customers_by_id:
                self._customers_by_id[cid]["holdings"].append({
                    "asset_class": r["asset_class"],
                    "value":       _as_float(r.get("value")) or 0.0,
                    "label":       r.get("label"),
                })

        self._txns_by_customer: dict[str, list[dict]] = {}
        for r in sheets.get("transactions", []):
            cid = r["customer_id"]
            self._txns_by_customer.setdefault(cid, []).append({
                "transaction_id": r["transaction_id"],
                "customer_id":    cid,
                "date":           _as_str_date(r.get("date")),
                "amount":         _as_float(r.get("amount")) or 0.0,
                "currency":       r.get("currency") or "USD",
                "merchant":       r.get("merchant"),
                "category":       r.get("category"),
                "subcategory":    r.get("subcategory"),
                "is_recurring":   _as_bool(r.get("is_recurring")),
                "channel":        r.get("channel"),
            })
        for cid in self._txns_by_customer:
            self._txns_by_customer[cid].sort(key=lambda t: t["date"] or "", reverse=True)

        self._qa_by_customer: dict[str, dict] = {}
        for r in sheets.get("qa_responses", []):
            cid = r["customer_id"]
            qa = self._qa_by_customer.setdefault(cid, {
                "customer_id": cid,
                "captured_at": r.get("captured_at"),
                "responses":   [],
            })
            qa["responses"].append({
                "question_id": r.get("question_id"),
                "question":    r.get("question"),
                "answer":      r.get("answer"),
                "tag":         r.get("tag"),
            })

        self._products: list[dict] = []
        for r in sheets.get("products", []):
            self._products.append({
                "product_id":           r["product_id"],
                "name":                 r["name"],
                "type":                 r.get("type"),
                "asset_class":          r.get("asset_class"),
                "risk_rating":          _as_int(r.get("risk_rating")),
                "expected_return_band": [_as_float(r.get("return_min")) or 0.0,
                                         _as_float(r.get("return_max")) or 0.0],
                "lock_in_years":        _as_float(r.get("lock_in_years")) or 0.0,
                "min_ticket_size":      _as_float(r.get("min_ticket_size")) or 0.0,
                "tax_treatment":        r.get("tax_treatment"),
                "target_persona":       split_pipe(r.get("target_persona")),
                "regulatory_tags":      split_pipe(r.get("regulatory_tags")),
                "description":          r.get("description"),
            })
        self._products.sort(key=lambda p: p["product_id"])

        # Bankers — hash the seed password at load time.
        from .auth import hash_password
        self._bankers_by_id: dict[str, dict] = {}
        self._bankers_by_email: dict[str, dict] = {}
        for r in sheets.get("bankers", []):
            b = {
                "banker_id":     r["banker_id"],
                "email":         r["email"],
                "name":          r["name"],
                "title":         r.get("title"),
                "location":      r.get("location"),
                "avatar_color":  r.get("avatar_color"),
                "password_hash": hash_password(r["password"]),
            }
            self._bankers_by_id[b["banker_id"]] = b
            self._bankers_by_email[b["email"]] = b

        self._appointments: list[dict] = []
        for r in sheets.get("appointments", []):
            self._appointments.append({
                "appointment_id": _as_int(r.get("appointment_id")),
                "banker_id":      r["banker_id"],
                "customer_id":    r.get("customer_id"),
                "title":          r["title"],
                "scheduled_at":   _as_str_date(r.get("scheduled_at")),
                "duration_min":   _as_int(r.get("duration_min"), 30),
                "type":           r.get("type"),
                "medium":         r.get("medium"),
                "location":       r.get("location"),
                "agenda":         r.get("agenda"),
                "status":         r.get("status") or "scheduled",
                "notes":          r.get("notes"),
            })
        self._appointments.sort(key=lambda a: a["scheduled_at"] or "")

    # ---------- Customers ----------

    def list_customers(self) -> list[dict]:
        out = [self._customers_by_id[cid] for cid in self._customer_order]
        return sorted(out, key=lambda c: (-(c["aum"] or 0), c["name"]))

    def get_customer(self, cid: str) -> dict | None:
        return self._customers_by_id.get(cid)

    # ---------- Transactions ----------

    def get_transactions(self, cid: str) -> list[dict]:
        return list(self._txns_by_customer.get(cid, []))

    def transaction_count(self, cid: str) -> int:
        return len(self._txns_by_customer.get(cid, []))

    # ---------- Q&A ----------

    def get_qa(self, cid: str) -> dict | None:
        return self._qa_by_customer.get(cid)

    def has_qa(self, cid: str) -> bool:
        return cid in self._qa_by_customer

    # ---------- Products ----------

    def get_products(self) -> list[dict]:
        return list(self._products)

    # ---------- Bankers (used by auth) ----------

    def get_banker_by_email(self, email: str) -> dict | None:
        return self._bankers_by_email.get(email)

    def get_banker_by_id(self, banker_id: str) -> dict | None:
        return self._bankers_by_id.get(banker_id)

    # ---------- Audit / Feedback (in-memory) ----------

    def log_audit(self, entry: dict) -> None:
        e = dict(entry)
        e.setdefault("created_at", datetime.now(timezone.utc).isoformat())
        self._audit_log.append(e)

    def list_audit(self, limit: int = 200) -> list[dict]:
        items = sorted(self._audit_log, key=lambda e: e.get("created_at") or "", reverse=True)[:limit]
        return [{
            "customer_id":       e.get("customer_id"),
            "generated_at":      e.get("generated_at"),
            "model":             e.get("model"),
            "n_recommendations": e.get("n_recommendations"),
            "n_filtered":        e.get("n_filtered"),
            "created_at":        e.get("created_at"),
        } for e in items]

    def log_feedback(self, entry: dict) -> None:
        e = dict(entry)
        e.setdefault("created_at", datetime.now(timezone.utc).isoformat())
        self._feedback.append(e)

    def list_feedback(self, limit: int = 500) -> list[dict]:
        items = sorted(self._feedback, key=lambda e: e.get("created_at") or "", reverse=True)[:limit]
        return [{
            "customer_id": e.get("customer_id"),
            "product_id":  e.get("product_id"),
            "action":      e.get("action"),
            "reason":      e.get("reason"),
            "timestamp":   e.get("created_at"),
        } for e in items]

    # ---------- Appointments ----------

    def appointments_in_range(self, banker_id: str, start_iso: str, end_iso: str) -> list[dict]:
        out = []
        for a in self._appointments:
            if a["banker_id"] != banker_id:
                continue
            sched = a["scheduled_at"]
            if sched is None or sched < start_iso or sched >= end_iso:
                continue
            cust = None
            if a["customer_id"] and a["customer_id"] in self._customers_by_id:
                c = self._customers_by_id[a["customer_id"]]
                cust = {
                    "customer_id": c["customer_id"],
                    "name":        c["name"],
                    "segment":     c["segment"],
                    "aum":         c["aum"],
                    "city":        c["city"],
                    "kyc_tier":    c["kyc_tier"],
                }
            out.append({**a, "customer": cust})
        return out

    def banker_book_summary(self, banker_id: str) -> dict:
        total_n = len(self._customers_by_id)
        total_aum = sum((c["aum"] or 0) for c in self._customers_by_id.values())
        return {
            "clients_total":       total_n,
            "aum_total":           float(total_aum),
            "recommendations_30d": len(self._audit_log),
            "feedback_30d":        len(self._feedback),
        }


store = Store()
