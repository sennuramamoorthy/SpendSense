-- SpendSense schema
-- Loaded automatically by the postgres container on first start
-- (mounted at /docker-entrypoint-initdb.d/01-schema.sql).

CREATE TABLE IF NOT EXISTS customers (
    customer_id   TEXT PRIMARY KEY,
    name          TEXT NOT NULL,
    age           INTEGER NOT NULL,
    income_band   TEXT,
    kyc_tier      INTEGER NOT NULL DEFAULT 2,
    jurisdiction  TEXT NOT NULL DEFAULT 'US',
    segment       TEXT,
    aum           NUMERIC(14,2),
    last_review   DATE,
    advisor       TEXT,
    occupation    TEXT,
    city          TEXT,
    client_since  DATE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS holdings (
    id            BIGSERIAL PRIMARY KEY,
    customer_id   TEXT NOT NULL REFERENCES customers(customer_id) ON DELETE CASCADE,
    asset_class   TEXT NOT NULL,
    value         NUMERIC(14,2) NOT NULL,
    label         TEXT
);
CREATE INDEX IF NOT EXISTS idx_holdings_customer ON holdings(customer_id);

CREATE TABLE IF NOT EXISTS transactions (
    transaction_id TEXT PRIMARY KEY,
    customer_id    TEXT NOT NULL REFERENCES customers(customer_id) ON DELETE CASCADE,
    txn_date       DATE NOT NULL,
    amount         NUMERIC(12,2) NOT NULL,
    currency       TEXT NOT NULL DEFAULT 'USD',
    merchant       TEXT,
    category       TEXT,
    subcategory    TEXT,
    is_recurring   BOOLEAN NOT NULL DEFAULT FALSE,
    channel        TEXT
);
CREATE INDEX IF NOT EXISTS idx_txn_customer_date ON transactions(customer_id, txn_date DESC);
CREATE INDEX IF NOT EXISTS idx_txn_customer_category ON transactions(customer_id, category);

CREATE TABLE IF NOT EXISTS qa_sets (
    customer_id   TEXT PRIMARY KEY REFERENCES customers(customer_id) ON DELETE CASCADE,
    captured_at   TIMESTAMPTZ NOT NULL,
    responses     JSONB NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    product_id            TEXT PRIMARY KEY,
    name                  TEXT NOT NULL,
    type                  TEXT,
    asset_class           TEXT,
    risk_rating           INTEGER,
    expected_return_band  NUMERIC[],
    lock_in_years         NUMERIC,
    min_ticket_size       NUMERIC,
    tax_treatment         TEXT,
    target_persona        TEXT[],
    regulatory_tags       TEXT[],
    description           TEXT
);

CREATE TABLE IF NOT EXISTS audit_log (
    id                BIGSERIAL PRIMARY KEY,
    customer_id       TEXT REFERENCES customers(customer_id),
    generated_at      TIMESTAMPTZ NOT NULL,
    model             TEXT,
    n_recommendations INTEGER,
    n_filtered        INTEGER,
    payload           JSONB,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_audit_customer ON audit_log(customer_id, created_at DESC);

CREATE TABLE IF NOT EXISTS feedback (
    id            BIGSERIAL PRIMARY KEY,
    customer_id   TEXT REFERENCES customers(customer_id),
    product_id    TEXT REFERENCES products(product_id),
    action        TEXT NOT NULL,
    reason        TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_feedback_customer ON feedback(customer_id, created_at DESC);

-- ===== Banker auth =====
CREATE TABLE IF NOT EXISTS bankers (
    banker_id     TEXT PRIMARY KEY,
    email         TEXT UNIQUE NOT NULL,
    name          TEXT NOT NULL,
    title         TEXT,
    location      TEXT,
    avatar_color  TEXT,
    password_hash TEXT NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ===== Appointments =====
CREATE TABLE IF NOT EXISTS appointments (
    appointment_id BIGSERIAL PRIMARY KEY,
    banker_id      TEXT NOT NULL REFERENCES bankers(banker_id) ON DELETE CASCADE,
    customer_id    TEXT REFERENCES customers(customer_id) ON DELETE SET NULL,
    title          TEXT NOT NULL,
    scheduled_at   TIMESTAMPTZ NOT NULL,
    duration_min   INTEGER NOT NULL DEFAULT 30,
    type           TEXT,                -- annual_review, proposal, prospect_call, follow_up, internal
    medium         TEXT,                -- in_person, video, phone
    location       TEXT,
    agenda         TEXT,
    status         TEXT NOT NULL DEFAULT 'scheduled', -- scheduled, completed, cancelled, no_show
    notes          TEXT,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_appointments_banker_time ON appointments(banker_id, scheduled_at);
CREATE INDEX IF NOT EXISTS idx_appointments_customer ON appointments(customer_id);
