# SpendSense — Lean PRD

## 1. Overview
SpendSense is an AI-powered recommendation tool for financial advisors at an investment bank. It ingests a customer's credit card transactions and their financial-planning Q&A responses, matches them against the bank's catalog of investment products, and surfaces the most suitable products to the advisor along with a justification.

## 2. Problem
Advisors today manually piece together a customer's spending behavior, stated goals, and risk profile, then mentally map them to dozens of investment products. This is slow, inconsistent across advisors, and biased toward products the advisor knows best — leading to missed cross-sell opportunities and weaker customer outcomes.

## 3. Goals & Non-Goals

**Goals**
- Give advisors a ranked shortlist (top 3–5) of investment products per customer with reasoning.
- Cut advisor prep time per client meeting by ≥50%.
- Increase product-fit accuracy (advisor acceptance rate of suggestions ≥70%).

**Non-Goals (v1)**
- No direct customer-facing recommendations — advisor stays in the loop.
- No automated trade execution.
- No portfolio rebalancing or ongoing monitoring.

## 4. Users
- **Primary:** Financial advisors / relationship managers at the investment bank.
- **Secondary:** Compliance & product teams (audit trail, governance).

## 5. Inputs (Per Customer)
1. **Credit card transactions** — categorized (e.g., travel, groceries, luxury, healthcare, education), with amount, date, merchant.
2. **Financial planning Q&A** — structured responses on:
   - Short-term goals (1–3 yrs): emergency fund, vacation, home down payment, etc.
   - Long-term goals (5+ yrs): retirement, children's education, wealth building.
   - Risk tolerance, investment horizon, liquidity needs, dependents.
3. **(Static)** Customer demographics: age, income band, existing holdings (read-only context).

## 6. Reference Data
- **Investment product catalog**: mutual funds, ETFs, bonds, structured products, insurance-linked products, retirement plans. Each product carries: risk rating, expected return band, lock-in, min ticket size, target persona, tax treatment.

## 7. Core Workflow
1. Advisor opens a customer profile in SpendSense.
2. System pulls latest transactions + Q&A.
3. AI engine generates:
   - **Spending profile signals** (e.g., high discretionary spend, large education outflows, low savings buffer).
   - **Goal-derived constraints** (horizon, risk, liquidity).
   - **Ranked product shortlist** with per-product rationale citing the source signals.
4. Advisor reviews, accepts/rejects/edits, and shares with customer.
5. Feedback (accept/reject + reason) is logged for model improvement.

## 8. AI / Model Approach (v1)
- **Retrieval-Augmented Generation (RAG)** over the product catalog.
- **Feature extraction layer**: rules + LLM summarization to convert raw transactions and Q&A into a structured customer profile (JSON).
- **Reasoning layer**: LLM (Claude) ranks products against the profile, returns JSON: `{product_id, score, rationale, signals_used}`.
- **Guardrails**: products filtered by suitability rules (risk, KYC tier, regulatory eligibility) before LLM ranking — model cannot recommend ineligible products.

## 9. Functional Requirements
- F1. Ingest transaction CSV/API feed and Q&A responses.
- F2. Generate structured customer profile.
- F3. Return top-N product recommendations with rationale.
- F4. Advisor UI: customer view, recommendations panel, accept/reject, notes.
- F5. Audit log of every recommendation, inputs used, and advisor action.
- F6. Feedback capture loop.

## 10. Non-Functional Requirements
- Recommendation latency: < 5s p95.
- Data residency & encryption per bank policy; PII redaction before LLM calls.
- Explainability: every recommendation must cite the signals and Q&A items it used.
- Compliance: human-in-the-loop, no autonomous customer outreach.

## 11. Success Metrics
- Advisor acceptance rate of top-3 suggestions.
- Time-to-prepare per client meeting.
- Conversion: % of accepted suggestions that close.
- Coverage: % of active customers with a fresh recommendation < 30 days old.

## 12. Risks & Mitigations
- **Hallucinated products** → constrain LLM to catalog via RAG + post-filter.
- **Bias toward popular products** → diversity constraint in ranking.
- **Stale data** → freshness SLAs on transaction & Q&A feeds.
- **Regulatory** → suitability rules engine runs before and after the LLM.

## 13. Milestones (Indicative)
- M1 (4 wks): Data pipeline + structured profile generation.
- M2 (4 wks): Product catalog ingestion + RAG ranking prototype.
- M3 (3 wks): Advisor UI + feedback loop.
- M4 (3 wks): Compliance guardrails, audit, pilot with 5–10 advisors.

## 14. Open Questions
- Source-of-truth system for the product catalog?
- Q&A delivery channel — existing CRM form or new flow?
- Which LLM hosting model meets the bank's data-residency requirements?

---

## Appendix A — Data Schemas

### A.1 Credit Card Transaction
```json
{
  "transaction_id": "txn_8821",
  "customer_id": "cust_001",
  "card_id": "card_visa_4421",
  "date": "2026-04-12",
  "amount": 245.30,
  "currency": "USD",
  "merchant": "Delta Airlines",
  "mcc": "4511",
  "category": "Travel",
  "subcategory": "Airlines",
  "is_recurring": false,
  "channel": "online"
}
```

### A.2 Financial Planning Q&A
```json
{
  "customer_id": "cust_001",
  "captured_at": "2026-04-20T10:15:00Z",
  "responses": [
    {
      "question_id": "q_horizon",
      "question": "When do you expect to need the bulk of these funds?",
      "answer": "10+ years",
      "tag": "horizon_long"
    },
    {
      "question_id": "q_risk",
      "question": "How would you react to a 20% portfolio drop in a year?",
      "answer": "Hold and add more",
      "tag": "risk_high"
    },
    {
      "question_id": "q_short_goal",
      "question": "Any major expense in the next 1–3 years?",
      "answer": "Home down payment in 2 years (~$80k)",
      "tag": "goal_short_home"
    },
    {
      "question_id": "q_long_goal",
      "question": "Primary long-term goal?",
      "answer": "Retirement at 60 + child's education",
      "tag": "goal_long_retirement_education"
    }
  ]
}
```

### A.3 Derived Customer Profile (output of feature-extraction layer)
```json
{
  "customer_id": "cust_001",
  "as_of": "2026-04-26",
  "spending_signals": {
    "monthly_avg_spend": 4820,
    "discretionary_ratio": 0.42,
    "top_categories": ["Travel", "Dining", "Education"],
    "education_outflows_annual": 12400,
    "luxury_index": 0.18,
    "savings_buffer_months": 2.1
  },
  "goals": {
    "short_term": [{"type": "home_down_payment", "amount": 80000, "horizon_years": 2}],
    "long_term": [
      {"type": "retirement", "horizon_years": 25},
      {"type": "child_education", "horizon_years": 12}
    ]
  },
  "risk_profile": {"tolerance": "high", "capacity": "medium"},
  "liquidity_need": "medium",
  "constraints": {"min_horizon_years": 2, "tax_jurisdiction": "US"}
}
```

### A.4 Investment Product (Catalog Entry)
```json
{
  "product_id": "prod_eq_growth_01",
  "name": "Global Equity Growth Fund",
  "type": "mutual_fund",
  "asset_class": "equity",
  "risk_rating": 4,
  "expected_return_band": [0.08, 0.12],
  "lock_in_years": 0,
  "min_ticket_size": 1000,
  "tax_treatment": "LTCG_eligible",
  "target_persona": ["long_horizon", "high_risk"],
  "regulatory_tags": ["KYC_tier2", "US_eligible"],
  "description": "Diversified global equity fund focused on growth..."
}
```

### A.5 Recommendation Output
```json
{
  "customer_id": "cust_001",
  "generated_at": "2026-04-26T11:02:00Z",
  "recommendations": [
    {
      "product_id": "prod_eq_growth_01",
      "rank": 1,
      "score": 0.91,
      "rationale": "Aligns with 25-yr retirement horizon and high risk tolerance. Customer's discretionary spend headroom supports SIP of $1.5k/mo.",
      "signals_used": ["goal_long_retirement", "risk_high", "discretionary_ratio:0.42"],
      "suitability_check": "passed"
    }
  ],
  "filtered_out": [
    {"product_id": "prod_struct_06", "reason": "horizon_mismatch"}
  ]
}
```

---

## Appendix B — Advisor UI Wireflow

### B.1 Screens
1. **Advisor Home / Book of Clients**
   - List of customers with: name, last review date, recommendation freshness badge, AUM, alert chips (e.g., "new Q&A submitted").
   - Action: search, filter by freshness, click into customer.

2. **Customer 360**
   - Header: name, age, segment, risk tier, KYC status.
   - Tabs: Overview · Spending · Goals & Q&A · Holdings · **Recommendations**.
   - Side panel: "Generate Recommendations" button (shows last-run timestamp).

3. **Spending Tab**
   - Category donut, monthly trend, top merchants, derived signals (chips: "High travel spend", "Education outflows trending up").

4. **Goals & Q&A Tab**
   - Grouped by short-term / long-term. Each Q&A item editable. Risk profile summary.

5. **Recommendations Tab (core screen)**
   - Top of page: derived profile summary (risk, horizon, liquidity).
   - Ranked product cards (3–5):
     - Product name, type, risk badge, expected return.
     - **Why this product** — bulleted rationale citing signals + Q&A items (clickable → highlights source).
     - Suitability check status (✓ passed / ⚠ flagged).
     - Actions: **Accept**, **Reject (reason)**, **Edit allocation**, **Add to proposal**.
   - "Filtered out" collapsible section showing rejected products and reason (transparency).

6. **Proposal Builder**
   - Drag-accepted products into a proposal. Set allocation %. Generate client-facing PDF.

7. **Audit Log (compliance view)**
   - Per recommendation: inputs hash, model version, timestamp, advisor action, final outcome.

### B.2 Key Interaction States
- **Empty state**: no Q&A on file → CTA to send Q&A form.
- **Stale state**: recommendation > 30 days old → banner + regenerate.
- **Loading**: skeleton cards, < 5s expected.
- **Error**: model failure → show last-known recommendation + retry.
- **Guardrail block**: if no products pass suitability, show "No eligible products — review constraints" instead of forcing output.

### B.3 Flow (happy path)
`Home → Customer 360 → Recommendations tab → Generate → Review cards → Accept 2 + Reject 1 (reason) → Add to Proposal → Send`

---

## Appendix C — Model Evaluation Plan

### C.1 Evaluation Goals
- **Suitability**: recommendations comply with risk/horizon/regulatory constraints (must approach 100%).
- **Relevance**: advisors agree the suggestions fit the customer.
- **Diversity**: shortlist isn't dominated by one product family.
- **Faithfulness**: rationale accurately reflects signals (no hallucination).

### C.2 Datasets
1. **Golden set** (~200 synthetic + anonymized real customers): each labeled by 2 senior advisors with an "ideal" product set.
2. **Edge cases**: low data (no Q&A), conflicting signals (high risk answer + conservative spending), regulatory exclusions, ultra-HNW.
3. **Holdout**: 20% never seen during prompt iteration.

### C.3 Offline Metrics
| Metric | Definition | Target (v1) |
|---|---|---|
| Suitability pass rate | % recs passing rule engine | 100% |
| Top-3 hit rate | ≥1 advisor-labeled "ideal" product in top-3 | ≥75% |
| nDCG@5 | Ranking quality vs advisor labels | ≥0.70 |
| Diversity@5 | Unique asset classes in top-5 / 5 | ≥0.6 |
| Rationale faithfulness | LLM-judge + human spot-check that cited signals exist in profile | ≥95% |
| Latency p95 | End-to-end recommendation time | < 5s |

### C.4 Online Metrics (Pilot)
- Advisor acceptance rate of top-3 (≥70%).
- Reject-reason distribution (detect systematic failure modes).
- Proposal-to-close conversion lift vs control advisors.
- Time-to-prepare per meeting (target: −50%).

### C.5 Evaluation Methods
- **Rule-engine harness**: deterministic checks for suitability and regulatory filters; runs on every model change.
- **LLM-as-judge**: scores rationale faithfulness and customer-fit on a rubric; calibrated against human raters quarterly.
- **Human review panel**: 2 senior advisors blind-review 50 cases per release; inter-rater agreement tracked (Cohen's κ ≥ 0.6).
- **A/B testing**: pilot cohort vs control on online metrics for 8 weeks.
- **Regression suite**: golden-set replay on every prompt/model change; block release if any metric drops > 3 pts.

### C.6 Feedback Loop
- Advisor accept/reject + reason → labeled training signal.
- Weekly review of rejected recommendations → root-cause tagging (bad signal extraction, ranking error, missing product metadata).
- Quarterly re-tune of feature extraction prompts and ranking rubric.

### C.7 Failure Mode Watchlist
- Hallucinated products (catalog drift) — mitigated by RAG + ID validation.
- Over-recommending recent/popular products — diversity constraint + monitoring.
- Stale customer data leading to confidently wrong recs — freshness SLA + UI banner.
- Prompt injection via Q&A free-text — sanitize and treat Q&A as data, not instructions.
