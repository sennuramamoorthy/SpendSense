"""Synthetic seed data → one Excel workbook (`backend/data/spendsense_seed.xlsx`).

Run directly to regenerate the seed file:
    python -m app.data_gen
"""
from __future__ import annotations
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .excel_io import write_xlsx

random.seed(42)

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
XLSX_PATH = DATA_DIR / "spendsense_seed.xlsx"

CATEGORIES = {
    "Travel": ["Delta Airlines", "Marriott", "Uber", "Airbnb"],
    "Dining": ["Chipotle", "Starbucks", "Local Bistro", "DoorDash"],
    "Groceries": ["Whole Foods", "Trader Joe's", "Costco"],
    "Education": ["Coursera", "Local Tuition Center", "University Tuition"],
    "Healthcare": ["CVS Pharmacy", "Walgreens", "MedClinic"],
    "Luxury": ["Nordstrom", "Apple Store", "Tiffany & Co"],
    "Utilities": ["Comcast", "PG&E", "AT&T"],
    "Entertainment": ["Netflix", "Spotify", "AMC Theatres"],
}


def gen_transactions(customer_id: str, profile: str, months: int = 6) -> list[dict]:
    weights = {
        "young_aggressive": {"Travel": 0.25, "Dining": 0.25, "Entertainment": 0.15,
                             "Groceries": 0.1, "Luxury": 0.15, "Utilities": 0.05, "Healthcare": 0.05},
        "family_balanced":  {"Groceries": 0.25, "Education": 0.2, "Healthcare": 0.1,
                             "Travel": 0.1, "Dining": 0.15, "Utilities": 0.1, "Entertainment": 0.1},
        "pre_retiree":      {"Healthcare": 0.25, "Travel": 0.2, "Groceries": 0.2,
                             "Dining": 0.15, "Utilities": 0.1, "Entertainment": 0.1},
        "hnw":              {"Luxury": 0.3, "Travel": 0.25, "Dining": 0.2,
                             "Groceries": 0.05, "Healthcare": 0.05, "Entertainment": 0.15},
    }[profile]
    monthly_spend = {"young_aggressive": 4500, "family_balanced": 6800,
                     "pre_retiree": 5200, "hnw": 22000}[profile]

    txns = []
    today = date.today()
    for m in range(months):
        month_start = today - timedelta(days=30 * (m + 1))
        n = random.randint(60, 110)
        for i in range(n):
            cat = random.choices(list(weights), weights=list(weights.values()))[0]
            merchant = random.choice(CATEGORIES[cat])
            d = month_start + timedelta(days=random.randint(0, 29))
            base = monthly_spend / n
            amount = round(max(5, random.gauss(base, base * 0.6)), 2)
            txns.append({
                "transaction_id": f"txn_{customer_id}_{m}_{i}",
                "customer_id": customer_id,
                "date": d.isoformat(),
                "amount": amount,
                "currency": "USD",
                "merchant": merchant,
                "category": cat,
                "subcategory": None,
                "is_recurring": cat in ("Utilities", "Entertainment"),
                "channel": random.choice(["online", "in_store"]),
            })
    return txns


QA_TEMPLATES = {
    "young_aggressive": [
        ("q_horizon", "When do you expect to need the bulk of these funds?", "10+ years", "horizon_long"),
        ("q_risk", "How would you react to a 20% portfolio drop in a year?", "Hold and add more", "risk_high"),
        ("q_short_goal", "Any major expense in the next 1-3 years?", "Maybe a home down payment", "goal_short_home"),
        ("q_long_goal", "Primary long-term goal?", "Wealth building and early retirement", "goal_long_retirement"),
        ("q_liquidity", "How important is quick access to funds?", "Somewhat important", "liquidity_medium"),
    ],
    "family_balanced": [
        ("q_horizon", "When do you expect to need the bulk of these funds?", "5-10 years", "horizon_medium"),
        ("q_risk", "How would you react to a 20% portfolio drop in a year?", "Stay invested but worried", "risk_medium"),
        ("q_short_goal", "Any major expense in the next 1-3 years?", "Family vacation and home renovation", "goal_short_other"),
        ("q_long_goal", "Primary long-term goal?", "Children's education and retirement", "goal_long_education_retirement"),
        ("q_liquidity", "How important is quick access to funds?", "Very important", "liquidity_high"),
    ],
    "pre_retiree": [
        ("q_horizon", "When do you expect to need the bulk of these funds?", "3-5 years", "horizon_short"),
        ("q_risk", "How would you react to a 20% portfolio drop in a year?", "Reduce exposure", "risk_low"),
        ("q_short_goal", "Any major expense in the next 1-3 years?", "Healthcare reserve and travel", "goal_short_health"),
        ("q_long_goal", "Primary long-term goal?", "Comfortable retirement and legacy", "goal_long_retirement"),
        ("q_liquidity", "How important is quick access to funds?", "Very important", "liquidity_high"),
    ],
    "hnw": [
        ("q_horizon", "When do you expect to need the bulk of these funds?", "10+ years", "horizon_long"),
        ("q_risk", "How would you react to a 20% portfolio drop in a year?", "Buy the dip aggressively", "risk_high"),
        ("q_short_goal", "Any major expense in the next 1-3 years?", "Second home purchase", "goal_short_home"),
        ("q_long_goal", "Primary long-term goal?", "Wealth preservation and legacy planning", "goal_long_legacy"),
        ("q_liquidity", "How important is quick access to funds?", "Not very important", "liquidity_low"),
    ],
}


CUSTOMERS = [
    {"customer_id": "cust_001", "name": "Aarav Mehta",   "age": 29, "income_band": "100-150k", "profile": "young_aggressive",
     "segment": "Mass Affluent", "aum": 185000,  "last_review": "2026-03-18", "advisor": "K. Walsh",
     "occupation": "Software Engineer",  "city": "San Francisco, CA",  "client_since": "2022-06-01",
     "holdings": [
         {"asset_class": "equity", "value": 142000, "label": "US Total Market"},
         {"asset_class": "cash",   "value": 28000,  "label": "Money Market"},
         {"asset_class": "fixed_income", "value": 15000, "label": "Short Treasuries"},
     ]},
    {"customer_id": "cust_002", "name": "Priya Shah",    "age": 41, "income_band": "150-250k", "profile": "family_balanced",
     "segment": "Affluent",      "aum": 720000,  "last_review": "2026-04-02", "advisor": "K. Walsh",
     "occupation": "Marketing Director",  "city": "Boston, MA",  "client_since": "2018-09-12",
     "holdings": [
         {"asset_class": "equity", "value": 410000, "label": "US Large Cap Blend"},
         {"asset_class": "fixed_income", "value": 220000, "label": "IG Corporate Bonds"},
         {"asset_class": "real_estate", "value": 60000, "label": "REIT ETF"},
         {"asset_class": "cash", "value": 30000, "label": "Money Market"},
     ]},
    {"customer_id": "cust_003", "name": "Robert Chen",   "age": 58, "income_band": "200-300k", "profile": "pre_retiree",
     "segment": "High Net Worth", "aum": 1850000, "last_review": "2026-02-25", "advisor": "K. Walsh",
     "occupation": "VP Engineering",  "city": "Seattle, WA",  "client_since": "2014-03-20",
     "holdings": [
         {"asset_class": "equity", "value": 720000, "label": "Dividend Aristocrats"},
         {"asset_class": "fixed_income", "value": 820000, "label": "Muni + IG Bonds"},
         {"asset_class": "cash", "value": 210000, "label": "T-Bills"},
         {"asset_class": "alternative", "value": 100000, "label": "REIT + Commodities"},
     ]},
    {"customer_id": "cust_004", "name": "Elena Rossi",   "age": 47, "income_band": "500k+",    "profile": "hnw",
     "segment": "UHNW",           "aum": 12400000, "last_review": "2026-04-22", "advisor": "K. Walsh",
     "occupation": "Founder & CEO",  "city": "New York, NY",  "client_since": "2016-11-05",
     "holdings": [
         {"asset_class": "equity", "value": 5800000, "label": "Global Equity"},
         {"asset_class": "alternative", "value": 3100000, "label": "PE / Hedge Funds"},
         {"asset_class": "fixed_income", "value": 1900000, "label": "Muni + IG"},
         {"asset_class": "real_estate", "value": 1200000, "label": "Direct + REITs"},
         {"asset_class": "cash", "value": 400000, "label": "Cash Mgmt"},
     ]},
    {"customer_id": "cust_005", "name": "James O'Brien", "age": 34, "income_band": "100-150k", "profile": "family_balanced",
     "segment": "Mass Affluent",  "aum": 245000,  "last_review": "2026-04-10", "advisor": "K. Walsh",
     "occupation": "Civil Engineer",  "city": "Austin, TX",  "client_since": "2020-01-15",
     "holdings": [
         {"asset_class": "equity", "value": 140000, "label": "Target Date 2055"},
         {"asset_class": "cash", "value": 65000, "label": "HYSA"},
         {"asset_class": "fixed_income", "value": 40000, "label": "I Bonds"},
     ]},
]


PRODUCTS = [
    {"product_id": "prod_eq_growth_01", "name": "Global Equity Growth Fund", "type": "mutual_fund",
     "asset_class": "equity", "risk_rating": 4, "expected_return_band": [0.08, 0.12], "lock_in_years": 0,
     "min_ticket_size": 1000, "tax_treatment": "LTCG_eligible",
     "target_persona": ["long_horizon", "high_risk"], "regulatory_tags": ["KYC_tier2", "US_eligible"],
     "description": "Diversified global equity fund focused on growth across developed and emerging markets."},
    {"product_id": "prod_eq_dividend_02", "name": "US Dividend Aristocrats ETF", "type": "etf",
     "asset_class": "equity", "risk_rating": 3, "expected_return_band": [0.06, 0.09], "lock_in_years": 0,
     "min_ticket_size": 100, "tax_treatment": "qualified_dividends",
     "target_persona": ["medium_horizon", "income"], "regulatory_tags": ["KYC_tier1", "US_eligible"],
     "description": "Tracks S&P 500 companies with 25+ years of dividend growth. Income + modest growth."},
    {"product_id": "prod_bond_govt_03", "name": "US Treasury Bond Fund", "type": "bond_fund",
     "asset_class": "fixed_income", "risk_rating": 1, "expected_return_band": [0.03, 0.045], "lock_in_years": 0,
     "min_ticket_size": 500, "tax_treatment": "federal_taxable",
     "target_persona": ["short_horizon", "low_risk", "liquidity_high"], "regulatory_tags": ["KYC_tier1", "US_eligible"],
     "description": "Capital-preservation focused fund holding US Treasuries across the curve."},
    {"product_id": "prod_bond_corp_04", "name": "Investment-Grade Corporate Bond ETF", "type": "etf",
     "asset_class": "fixed_income", "risk_rating": 2, "expected_return_band": [0.045, 0.055], "lock_in_years": 0,
     "min_ticket_size": 100, "tax_treatment": "taxable",
     "target_persona": ["medium_horizon", "income"], "regulatory_tags": ["KYC_tier1", "US_eligible"],
     "description": "Diversified investment-grade US corporate bond exposure."},
    {"product_id": "prod_target_2050_05", "name": "Target Retirement 2050 Fund", "type": "mutual_fund",
     "asset_class": "multi_asset", "risk_rating": 3, "expected_return_band": [0.06, 0.09], "lock_in_years": 0,
     "min_ticket_size": 500, "tax_treatment": "qualified_account",
     "target_persona": ["long_horizon", "retirement"], "regulatory_tags": ["KYC_tier1", "US_eligible"],
     "description": "Glide-path fund auto-rebalancing from equity-heavy to bond-heavy by 2050."},
    {"product_id": "prod_target_2030_06", "name": "Target Retirement 2030 Fund", "type": "mutual_fund",
     "asset_class": "multi_asset", "risk_rating": 2, "expected_return_band": [0.04, 0.06], "lock_in_years": 0,
     "min_ticket_size": 500, "tax_treatment": "qualified_account",
     "target_persona": ["short_horizon", "retirement"], "regulatory_tags": ["KYC_tier1", "US_eligible"],
     "description": "Conservative glide path for investors approaching retirement near 2030."},
    {"product_id": "prod_money_mkt_07", "name": "Premium Money Market Fund", "type": "mmf",
     "asset_class": "cash", "risk_rating": 1, "expected_return_band": [0.045, 0.052], "lock_in_years": 0,
     "min_ticket_size": 100, "tax_treatment": "taxable",
     "target_persona": ["short_horizon", "liquidity_high"], "regulatory_tags": ["KYC_tier1", "US_eligible"],
     "description": "Highly liquid cash-equivalent yielding short-term rates. Ideal for emergency reserves."},
    {"product_id": "prod_529_edu_08", "name": "529 Education Savings Plan", "type": "plan",
     "asset_class": "multi_asset", "risk_rating": 3, "expected_return_band": [0.05, 0.08], "lock_in_years": 0,
     "min_ticket_size": 250, "tax_treatment": "tax_advantaged_education",
     "target_persona": ["education_goal"], "regulatory_tags": ["KYC_tier1", "US_eligible"],
     "description": "Tax-advantaged plan for qualified education expenses."},
    {"product_id": "prod_struct_09", "name": "5Y Equity-Linked Structured Note", "type": "structured",
     "asset_class": "structured", "risk_rating": 4, "expected_return_band": [0.07, 0.11], "lock_in_years": 5,
     "min_ticket_size": 50000, "tax_treatment": "complex",
     "target_persona": ["long_horizon", "high_risk", "hnw"], "regulatory_tags": ["KYC_tier3", "US_eligible"],
     "description": "Principal-at-risk note linked to S&P 500 with 100% upside participation, capped 60%."},
    {"product_id": "prod_alt_hedge_10", "name": "Multi-Strategy Hedge Fund Access", "type": "alternative",
     "asset_class": "alternative", "risk_rating": 4, "expected_return_band": [0.07, 0.10], "lock_in_years": 2,
     "min_ticket_size": 250000, "tax_treatment": "complex",
     "target_persona": ["hnw", "long_horizon"], "regulatory_tags": ["KYC_tier3", "accredited", "US_eligible"],
     "description": "Diversified hedge-fund-of-funds; accredited investors only."},
    {"product_id": "prod_reit_11", "name": "Diversified REIT ETF", "type": "etf",
     "asset_class": "real_estate", "risk_rating": 3, "expected_return_band": [0.05, 0.08], "lock_in_years": 0,
     "min_ticket_size": 100, "tax_treatment": "taxable",
     "target_persona": ["medium_horizon", "income", "diversifier"], "regulatory_tags": ["KYC_tier1", "US_eligible"],
     "description": "Broad US REIT exposure for income and inflation hedging."},
    {"product_id": "prod_muni_12", "name": "Municipal Bond Fund (Tax-Free)", "type": "bond_fund",
     "asset_class": "fixed_income", "risk_rating": 2, "expected_return_band": [0.035, 0.045], "lock_in_years": 0,
     "min_ticket_size": 1000, "tax_treatment": "tax_exempt_federal",
     "target_persona": ["high_income", "tax_aware"], "regulatory_tags": ["KYC_tier1", "US_eligible"],
     "description": "Federal-tax-exempt income from a diversified muni portfolio. Best for high-bracket investors."},
]


BANKERS = [
    {
        "banker_id": "bkr_kwalsh",
        "email": "kate.walsh@spendsense.bank",
        "name": "Kate Walsh",
        "title": "Senior Investment Advisor",
        "location": "New York, NY",
        "avatar_color": "#1F5FE8",
        "password": "demo1234",
    },
]


def gen_appointments(banker_id: str, customer_ids: list[str]) -> list[dict]:
    today = datetime.now(timezone.utc).date()
    items = []
    appointment_id = 1

    today_slots = [
        (9, 0,   60, customer_ids[0], "Annual Review",            "annual_review", "video",     None,                                        "Review portfolio performance YTD; discuss inflation hedge."),
        (10, 30, 30, customer_ids[4], "Goals Check-in",           "follow_up",     "phone",     None,                                        "Quick alignment on home down-payment timing."),
        (12, 0,  60, None,            "Internal — Pipeline Sync", "internal",      "in_person", "Conference Room 4",                          "Weekly book review with the team."),
        (13, 30, 45, customer_ids[1], "Proposal Review",          "proposal",      "in_person", "Boston Office — Meeting Room A",             "Walk through 529 + Target 2050 proposal generated yesterday."),
        (15, 0,  60, customer_ids[2], "Pre-Retirement Planning",  "annual_review", "in_person", "Seattle Office",                             "Glide-path adjustments; muni bond ladder."),
        (16, 30, 45, customer_ids[3], "Quarterly Review (UHNW)",  "annual_review", "video",     None,                                        "Q1 alts performance; PE capital call schedule."),
    ]
    for h, m, dur, cust, title, typ, medium, loc, agenda in today_slots:
        ts = datetime(today.year, today.month, today.day, h, m, tzinfo=timezone.utc)
        items.append({
            "appointment_id": appointment_id, "banker_id": banker_id, "customer_id": cust, "title": title,
            "scheduled_at": ts.isoformat(), "duration_min": dur,
            "type": typ, "medium": medium, "location": loc, "agenda": agenda,
            "status": "scheduled", "notes": None,
        })
        appointment_id += 1

    yesterday = today - timedelta(days=1)
    items.append({
        "appointment_id": appointment_id, "banker_id": banker_id, "customer_id": customer_ids[0],
        "title": "Onboarding Review",
        "scheduled_at": datetime(yesterday.year, yesterday.month, yesterday.day, 14, 0, tzinfo=timezone.utc).isoformat(),
        "duration_min": 60, "type": "follow_up", "medium": "video", "location": None,
        "agenda": "Confirmed risk profile + initial allocation.", "status": "completed", "notes": None,
    })
    appointment_id += 1

    tomorrow = today + timedelta(days=1)
    for h, m, cust, title in [
        (9, 30,  customer_ids[1], "Tax-Loss Harvesting Discussion"),
        (11, 0,  customer_ids[3], "Estate Planning Intro"),
        (14, 0,  None,            "Compliance Training"),
    ]:
        ts = datetime(tomorrow.year, tomorrow.month, tomorrow.day, h, m, tzinfo=timezone.utc)
        items.append({
            "appointment_id": appointment_id, "banker_id": banker_id, "customer_id": cust, "title": title,
            "scheduled_at": ts.isoformat(), "duration_min": 45,
            "type": "follow_up" if cust else "internal",
            "medium": "video" if cust else "in_person",
            "location": None if cust else "HQ Training Room",
            "agenda": None, "status": "scheduled", "notes": None,
        })
        appointment_id += 1

    return items


def build_seed() -> Path:
    """Generate every sheet and write the workbook. Returns the file path."""
    customers_out: list[dict] = []
    holdings_out: list[dict] = []
    txns_out: list[dict] = []
    qa_out: list[dict] = []

    for c in CUSTOMERS:
        customers_out.append({
            "customer_id":  c["customer_id"],
            "name":         c["name"],
            "age":          c["age"],
            "income_band":  c["income_band"],
            "kyc_tier":     3 if c["profile"] == "hnw" else 2,
            "jurisdiction": "US",
            "segment":      c.get("segment"),
            "aum":          c.get("aum"),
            "last_review":  c.get("last_review"),
            "advisor":      c.get("advisor"),
            "occupation":   c.get("occupation"),
            "city":         c.get("city"),
            "client_since": c.get("client_since"),
        })
        for h in c.get("holdings", []):
            holdings_out.append({
                "customer_id": c["customer_id"],
                "asset_class": h["asset_class"],
                "value":       h["value"],
                "label":       h.get("label"),
            })
        txns_out.extend(gen_transactions(c["customer_id"], c["profile"]))
        qa = {
            "customer_id": c["customer_id"],
            "captured_at": date.today().isoformat() + "T10:00:00Z",
            "responses": [
                {"question_id": qid, "question": q, "answer": a, "tag": tag}
                for qid, q, a, tag in QA_TEMPLATES[c["profile"]]
            ],
        }
        for r in qa["responses"]:
            qa_out.append({
                "customer_id": qa["customer_id"],
                "captured_at": qa["captured_at"],
                "question_id": r["question_id"],
                "question":    r["question"],
                "answer":      r["answer"],
                "tag":         r["tag"],
            })

    products_out = [{
        "product_id":       p["product_id"],
        "name":             p["name"],
        "type":             p["type"],
        "asset_class":      p["asset_class"],
        "risk_rating":      p["risk_rating"],
        "return_min":       p["expected_return_band"][0],
        "return_max":       p["expected_return_band"][1],
        "lock_in_years":    p["lock_in_years"],
        "min_ticket_size":  p["min_ticket_size"],
        "tax_treatment":    p["tax_treatment"],
        "target_persona":   p["target_persona"],
        "regulatory_tags":  p["regulatory_tags"],
        "description":      p["description"],
    } for p in PRODUCTS]

    customer_ids = [c["customer_id"] for c in CUSTOMERS]
    appointments_out = gen_appointments(BANKERS[0]["banker_id"], customer_ids)

    tables = {
        "customers":     customers_out,
        "holdings":      holdings_out,
        "transactions":  txns_out,
        "qa_responses":  qa_out,
        "products":      products_out,
        "bankers":       BANKERS,
        "appointments":  appointments_out,
    }
    write_xlsx(XLSX_PATH, tables)
    print(
        f"Wrote {XLSX_PATH}: "
        f"{len(customers_out)} customers, {len(holdings_out)} holdings, "
        f"{len(txns_out)} txns, {len(qa_out)} qa rows, "
        f"{len(products_out)} products, {len(BANKERS)} bankers, "
        f"{len(appointments_out)} appointments"
    )
    return XLSX_PATH


if __name__ == "__main__":
    build_seed()
