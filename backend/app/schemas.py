"""Pydantic schemas mirroring PRD Appendix A."""
from __future__ import annotations
from typing import List, Optional, Literal, Dict, Any
from pydantic import BaseModel, Field


class Transaction(BaseModel):
    transaction_id: str
    customer_id: str
    date: str
    amount: float
    currency: str = "USD"
    merchant: str
    category: str
    subcategory: Optional[str] = None
    is_recurring: bool = False
    channel: str = "online"


class QAResponse(BaseModel):
    question_id: str
    question: str
    answer: str
    tag: Optional[str] = None


class CustomerQA(BaseModel):
    customer_id: str
    captured_at: str
    responses: List[QAResponse]


class Holding(BaseModel):
    asset_class: str
    value: float
    label: str


class Customer(BaseModel):
    customer_id: str
    name: str
    age: int
    income_band: str
    kyc_tier: int = 2
    jurisdiction: str = "US"
    segment: Optional[str] = None
    aum: Optional[float] = None
    last_review: Optional[str] = None
    advisor: Optional[str] = None
    occupation: Optional[str] = None
    city: Optional[str] = None
    client_since: Optional[str] = None
    holdings: List[Holding] = []


class Goal(BaseModel):
    type: str
    horizon_years: int
    amount: Optional[float] = None


class SpendingSignals(BaseModel):
    monthly_avg_spend: float
    discretionary_ratio: float
    top_categories: List[str]
    education_outflows_annual: float = 0
    luxury_index: float = 0
    savings_buffer_months: float = 0


class CustomerProfile(BaseModel):
    customer_id: str
    as_of: str
    spending_signals: SpendingSignals
    goals: Dict[str, List[Goal]]
    risk_profile: Dict[str, str]
    liquidity_need: Literal["low", "medium", "high"]
    constraints: Dict[str, Any]


class Product(BaseModel):
    product_id: str
    name: str
    type: str
    asset_class: str
    risk_rating: int  # 1-5
    expected_return_band: List[float]
    lock_in_years: float
    min_ticket_size: float
    tax_treatment: str
    target_persona: List[str]
    regulatory_tags: List[str]
    description: str


class Recommendation(BaseModel):
    product_id: str
    rank: int
    score: float
    rationale: str
    signals_used: List[str]
    suitability_check: str = "passed"


class FilteredOut(BaseModel):
    product_id: str
    reason: str


class RecommendationResponse(BaseModel):
    customer_id: str
    generated_at: str
    profile: CustomerProfile
    recommendations: List[Recommendation]
    filtered_out: List[FilteredOut]


class FeedbackRequest(BaseModel):
    customer_id: str
    product_id: str
    action: Literal["accept", "reject"]
    reason: Optional[str] = None


# ===== Auth =====

class LoginRequest(BaseModel):
    email: str
    password: str


class Banker(BaseModel):
    banker_id: str
    email: str
    name: str
    title: Optional[str] = None
    location: Optional[str] = None
    avatar_color: Optional[str] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    banker: Banker


# ===== Appointments =====

class Appointment(BaseModel):
    appointment_id: int
    banker_id: str
    customer_id: Optional[str] = None
    title: str
    scheduled_at: str
    duration_min: int
    type: Optional[str] = None
    medium: Optional[str] = None
    location: Optional[str] = None
    agenda: Optional[str] = None
    status: str
    notes: Optional[str] = None
    # Joined customer info, populated for /me/appointments responses
    customer: Optional[Dict[str, Any]] = None
