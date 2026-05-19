"""FastAPI app exposing the recommendation pipeline."""
from __future__ import annotations
import os
from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from . import auth, db
from .auth import current_banker
from .schemas import FeedbackRequest, LoginRequest, TokenResponse
from .store import store
from .recommender import recommend, compute_spending_signals
from .llm import LLMError


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 1) Open Postgres pool
    db.open_pool()
    # 2) Apply schema (CREATE … IF NOT EXISTS — idempotent across restarts/upgrades)
    try:
        db.apply_schema()
        print("[startup] schema applied")
    except Exception as e:
        print(f"[startup] schema apply failed: {e}")
    # 3) Auto-seed on first boot
    if os.getenv("AUTO_SEED", "true").lower() in ("1", "true", "yes"):
        from . import seed_db
        if seed_db.is_empty():
            print("[startup] DB empty — seeding from JSON files…")
            seed_db.run(reset=False)
        else:
            # Top-up any tables that exist but are empty (e.g. bankers added in upgrade)
            need_topup = (
                db.fetch_one("SELECT COUNT(*) AS n FROM bankers")["n"] == 0
                or db.fetch_one("SELECT COUNT(*) AS n FROM appointments")["n"] == 0
            )
            if need_topup:
                print("[startup] new tables empty — topping up seed data…")
                seed_db.run(reset=False)
            else:
                print("[startup] DB already populated, skipping seed.")
    yield
    db.close_pool()


app = FastAPI(title="SpendSense API", version="0.2.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# Public — no auth
# ============================================================

@app.get("/health")
def health():
    return {
        "status": "ok",
        "customers": db.fetch_one("SELECT COUNT(*) AS n FROM customers")["n"],
        "products":  db.fetch_one("SELECT COUNT(*) AS n FROM products")["n"],
        "bankers":   db.fetch_one("SELECT COUNT(*) AS n FROM bankers")["n"],
    }


@app.post("/auth/login", response_model=TokenResponse)
def login(req: LoginRequest):
    banker = auth.authenticate(req.email, req.password)
    if not banker:
        raise HTTPException(401, "invalid email or password")
    token = auth.create_token(banker["banker_id"], banker["email"], banker["name"])
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=auth.JWT_EXP_HOURS * 3600,
        banker=banker,
    )


# ============================================================
# Auth-gated — all of these require Bearer token
# ============================================================

@app.get("/auth/me")
def me(banker: dict = Depends(current_banker)):
    return banker


@app.get("/me/dashboard")
def my_dashboard(banker: dict = Depends(current_banker)):
    """Today's appointments + KPI summary for the logged-in banker."""
    today_start, today_end = _today_window()
    tomorrow_end = today_end + timedelta(days=1)

    today = store.appointments_in_range(banker["banker_id"], today_start.isoformat(), today_end.isoformat())
    upcoming = store.appointments_in_range(banker["banker_id"], today_end.isoformat(), tomorrow_end.isoformat())
    book = store.banker_book_summary(banker["banker_id"])

    # Quick KPIs
    n_with_clients = sum(1 for a in today if a["customer_id"])
    aum_today = sum((a["customer"] or {}).get("aum") or 0 for a in today)
    next_up = next((a for a in today if a["status"] == "scheduled"
                    and datetime.fromisoformat(a["scheduled_at"]) > datetime.now(timezone.utc)), None)

    return {
        "banker": banker,
        "today": today,
        "tomorrow": upcoming,
        "kpis": {
            "appointments_today": len(today),
            "client_meetings_today": n_with_clients,
            "aum_today": aum_today,
            "next_appointment": next_up,
            **book,
        },
    }


@app.get("/me/appointments")
def my_appointments(
    banker: dict = Depends(current_banker),
    days_back: int = 7,
    days_ahead: int = 14,
):
    start = (datetime.now(timezone.utc) - timedelta(days=days_back)).replace(hour=0, minute=0, second=0, microsecond=0)
    end = (datetime.now(timezone.utc) + timedelta(days=days_ahead)).replace(hour=0, minute=0, second=0, microsecond=0)
    return store.appointments_in_range(banker["banker_id"], start.isoformat(), end.isoformat())


@app.get("/customers")
def list_customers(banker: dict = Depends(current_banker)):
    out = []
    for c in store.list_customers():
        out.append({
            **c,
            "transaction_count": store.transaction_count(c["customer_id"]),
            "has_qa": store.has_qa(c["customer_id"]),
        })
    return out


@app.get("/customers/{cid}")
def get_customer(cid: str, banker: dict = Depends(current_banker)):
    c = store.get_customer(cid)
    if not c:
        raise HTTPException(404, "customer not found")
    txns = store.get_transactions(cid)
    return {
        "customer": c,
        "transactions": txns,
        "qa": store.get_qa(cid),
        "spending_signals": compute_spending_signals(txns),
        "spending_breakdown": _spending_breakdown(txns),
        "spending_trend": _spending_trend(txns),
    }


@app.get("/products")
def list_products(banker: dict = Depends(current_banker)):
    return store.get_products()


@app.post("/customers/{cid}/recommend")
async def recommend_for(cid: str, banker: dict = Depends(current_banker)):
    c = store.get_customer(cid)
    if not c:
        raise HTTPException(404, "customer not found")
    qa = store.get_qa(cid)
    if not qa:
        raise HTTPException(400, "no Q&A on file")
    txns = store.get_transactions(cid)
    try:
        result = await recommend(c, txns, qa, store.get_products())
    except LLMError as e:
        raise HTTPException(502, f"LLM error: {e}")
    store.log_audit({
        "customer_id": cid,
        "generated_at": result["generated_at"],
        "model": os.getenv("LLM_MODEL", "local"),
        "n_recommendations": len(result["recommendations"]),
        "n_filtered": len(result["filtered_out"]),
        "result": result,
        "banker_id": banker["banker_id"],
    })
    return result


@app.post("/feedback")
def feedback(req: FeedbackRequest, banker: dict = Depends(current_banker)):
    store.log_feedback(req.model_dump())
    return {"ok": True}


@app.get("/audit")
def audit(banker: dict = Depends(current_banker)):
    return store.list_audit()


@app.get("/feedback")
def feedback_list(banker: dict = Depends(current_banker)):
    return store.list_feedback()


# ============================================================
# Helpers
# ============================================================

def _today_window():
    now = datetime.now(timezone.utc)
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)
    return start, end


def _spending_breakdown(txns):
    by_cat = defaultdict(float)
    for t in txns:
        by_cat[t["category"]] += t["amount"]
    total = sum(by_cat.values()) or 1
    return [
        {"category": k, "value": round(v, 2), "share": round(v / total, 4)}
        for k, v in sorted(by_cat.items(), key=lambda kv: -kv[1])
    ]


def _spending_trend(txns):
    by_month = defaultdict(lambda: defaultdict(float))
    for t in txns:
        ym = t["date"][:7]
        by_month[ym][t["category"]] += t["amount"]
    out = []
    for ym in sorted(by_month):
        row = {"month": ym, "total": round(sum(by_month[ym].values()), 2)}
        for cat, val in by_month[ym].items():
            row[cat] = round(val, 2)
        out.append(row)
    return out
