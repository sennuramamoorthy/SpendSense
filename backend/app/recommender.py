"""Core recommendation pipeline:
1. Spending feature extraction (deterministic, from transactions).
2. Goal/risk extraction from Q&A (LLM, structured JSON output).
3. Suitability filter (deterministic rules over the catalog).
4. LLM ranking with rationale.
"""
from __future__ import annotations
import json
from collections import defaultdict
from datetime import datetime
from statistics import mean
from typing import List, Dict, Any, Tuple

from .llm import chat, extract_json, LLMError


DISCRETIONARY = {"Travel", "Dining", "Luxury", "Entertainment"}


def compute_spending_signals(transactions: List[dict]) -> dict:
    if not transactions:
        return {
            "monthly_avg_spend": 0, "discretionary_ratio": 0,
            "top_categories": [], "education_outflows_annual": 0,
            "luxury_index": 0, "savings_buffer_months": 0,
        }
    by_month = defaultdict(float)
    by_cat = defaultdict(float)
    total = 0.0
    for t in transactions:
        ym = t["date"][:7]
        by_month[ym] += t["amount"]
        by_cat[t["category"]] += t["amount"]
        total += t["amount"]
    monthly_avg = round(mean(by_month.values()), 2) if by_month else 0
    discretionary = sum(v for k, v in by_cat.items() if k in DISCRETIONARY)
    discretionary_ratio = round(discretionary / total, 2) if total else 0
    top = sorted(by_cat.items(), key=lambda kv: kv[1], reverse=True)[:3]
    education_total = by_cat.get("Education", 0)
    months_observed = max(len(by_month), 1)
    education_annual = round(education_total / months_observed * 12, 2)
    luxury_index = round(by_cat.get("Luxury", 0) / total, 2) if total else 0
    # Savings buffer: assume 20% of monthly spend → months of buffer is unknowable from txns alone.
    # Proxy: lower discretionary ratio implies a higher buffer; clamp to [0.5, 6].
    savings_buffer = round(max(0.5, 6 - 8 * discretionary_ratio), 1)
    return {
        "monthly_avg_spend": monthly_avg,
        "discretionary_ratio": discretionary_ratio,
        "top_categories": [c for c, _ in top],
        "education_outflows_annual": education_annual,
        "luxury_index": luxury_index,
        "savings_buffer_months": savings_buffer,
    }


GOAL_EXTRACTION_SYSTEM = """You analyze a customer's financial planning Q&A and extract structured goals, risk profile, and constraints.

Return ONLY valid JSON with this exact schema:
{
  "goals": {
    "short_term": [{"type": "<snake_case_label>", "horizon_years": <int 1-3>, "amount": <number or null>}],
    "long_term":  [{"type": "<snake_case_label>", "horizon_years": <int 5-40>, "amount": <number or null>}]
  },
  "risk_profile": {"tolerance": "low|medium|high", "capacity": "low|medium|high"},
  "liquidity_need": "low|medium|high",
  "constraints": {"min_horizon_years": <int>, "tax_jurisdiction": "<code>"}
}

Use snake_case labels like "home_down_payment", "retirement", "child_education", "emergency_fund", "wealth_building", "legacy".
Be conservative on risk capacity if income/age suggest constraints.
Output ONLY the JSON object, no prose."""


async def extract_goals_via_llm(qa: dict, customer: dict) -> dict:
    user_msg = (
        f"Customer: age={customer['age']}, income_band={customer['income_band']}, "
        f"jurisdiction={customer['jurisdiction']}.\n\n"
        f"Q&A:\n{json.dumps(qa['responses'], indent=2)}\n\n"
        f"Extract the structured profile JSON now."
    )
    raw = await chat(GOAL_EXTRACTION_SYSTEM, user_msg, temperature=0.1)
    parsed = extract_json(raw)
    # Defensive defaults
    parsed.setdefault("goals", {"short_term": [], "long_term": []})
    parsed["goals"].setdefault("short_term", [])
    parsed["goals"].setdefault("long_term", [])
    parsed.setdefault("risk_profile", {"tolerance": "medium", "capacity": "medium"})
    parsed.setdefault("liquidity_need", "medium")
    parsed.setdefault("constraints", {"min_horizon_years": 1, "tax_jurisdiction": customer["jurisdiction"]})
    return parsed


def build_profile(customer: dict, transactions: List[dict], goal_extraction: dict) -> dict:
    return {
        "customer_id": customer["customer_id"],
        "as_of": datetime.utcnow().date().isoformat(),
        "spending_signals": compute_spending_signals(transactions),
        "goals": goal_extraction["goals"],
        "risk_profile": goal_extraction["risk_profile"],
        "liquidity_need": goal_extraction["liquidity_need"],
        "constraints": goal_extraction["constraints"],
    }


# ---------- Suitability rules ----------

RISK_TOLERANCE_TO_MAX_RATING = {"low": 2, "medium": 3, "high": 5}


def suitability_check(product: dict, profile: dict, customer: dict) -> Tuple[bool, str]:
    # Risk
    max_rating = RISK_TOLERANCE_TO_MAX_RATING.get(profile["risk_profile"]["tolerance"], 3)
    if product["risk_rating"] > max_rating:
        return False, "risk_above_tolerance"
    # KYC tier
    required_tier = next((int(t.split("tier")[1]) for t in product["regulatory_tags"]
                          if t.startswith("KYC_tier")), 1)
    if customer.get("kyc_tier", 1) < required_tier:
        return False, "kyc_tier_insufficient"
    # Accredited
    if "accredited" in product["regulatory_tags"]:
        if not (customer.get("kyc_tier", 1) >= 3 and customer["income_band"] in ("200-300k", "500k+")):
            return False, "not_accredited"
    # Lock-in vs short-term goals
    short_horizons = [g.get("horizon_years", 0) for g in profile["goals"].get("short_term", [])]
    if short_horizons and product["lock_in_years"] > min(short_horizons):
        return False, "lock_in_exceeds_short_horizon"
    # Min ticket size sanity vs income band (very rough)
    income_floor = {"100-150k": 100_000, "150-250k": 150_000, "200-300k": 200_000, "500k+": 500_000}
    annual = income_floor.get(customer["income_band"], 100_000)
    if product["min_ticket_size"] > 0.25 * annual:
        return False, "min_ticket_too_high_for_income"
    # Liquidity need vs lock-in
    if profile["liquidity_need"] == "high" and product["lock_in_years"] > 0:
        return False, "lock_in_violates_liquidity_need"
    return True, "passed"


def filter_products(products: List[dict], profile: dict, customer: dict):
    eligible, filtered = [], []
    for p in products:
        ok, reason = suitability_check(p, profile, customer)
        if ok:
            eligible.append(p)
        else:
            filtered.append({"product_id": p["product_id"], "reason": reason})
    return eligible, filtered


# ---------- LLM ranking ----------

RANKING_SYSTEM = """You are an investment recommendation assistant for a bank's financial advisor.
Given a customer profile and a list of ELIGIBLE products (already passed suitability), rank the top 3-5 best fits.

Rules:
- Recommend ONLY products from the provided eligible list. Do not invent products.
- Cite specific signals from the profile in each rationale.
- Prefer DIVERSITY across asset classes when possible (don't return 5 equity funds).
- Score is a float 0-1 representing fit confidence.

Return ONLY valid JSON with this schema:
{
  "recommendations": [
    {
      "product_id": "<id from eligible list>",
      "rank": <int starting at 1>,
      "score": <float 0-1>,
      "rationale": "<2-3 sentence explanation citing concrete signals>",
      "signals_used": ["<signal_label>", "..."]
    }
  ]
}

Output ONLY the JSON, no prose."""


async def rank_products_via_llm(profile: dict, eligible: List[dict]) -> List[dict]:
    if not eligible:
        return []
    # Compact product list for the prompt
    compact = [
        {
            "product_id": p["product_id"], "name": p["name"], "type": p["type"],
            "asset_class": p["asset_class"], "risk_rating": p["risk_rating"],
            "expected_return_band": p["expected_return_band"], "lock_in_years": p["lock_in_years"],
            "min_ticket_size": p["min_ticket_size"], "target_persona": p["target_persona"],
            "description": p["description"],
        } for p in eligible
    ]
    user_msg = (
        f"CUSTOMER PROFILE:\n{json.dumps(profile, indent=2)}\n\n"
        f"ELIGIBLE PRODUCTS:\n{json.dumps(compact, indent=2)}\n\n"
        f"Return the ranked recommendations JSON now."
    )
    raw = await chat(RANKING_SYSTEM, user_msg, temperature=0.2)
    parsed = extract_json(raw)
    recs = parsed.get("recommendations", [])
    # Validate product_ids
    eligible_ids = {p["product_id"] for p in eligible}
    cleaned = []
    for r in recs:
        if r.get("product_id") in eligible_ids:
            cleaned.append({
                "product_id": r["product_id"],
                "rank": int(r.get("rank", len(cleaned) + 1)),
                "score": float(r.get("score", 0.5)),
                "rationale": r.get("rationale", ""),
                "signals_used": r.get("signals_used", []),
                "suitability_check": "passed",
            })
    cleaned.sort(key=lambda x: x["rank"])
    return cleaned[:5]


async def recommend(customer: dict, transactions: List[dict], qa: dict, products: List[dict]) -> dict:
    goal_extraction = await extract_goals_via_llm(qa, customer)
    profile = build_profile(customer, transactions, goal_extraction)
    eligible, filtered = filter_products(products, profile, customer)
    recs = await rank_products_via_llm(profile, eligible)
    return {
        "customer_id": customer["customer_id"],
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "profile": profile,
        "recommendations": recs,
        "filtered_out": filtered,
    }
