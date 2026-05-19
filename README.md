# SpendSense

AI-powered investment-product recommendation tool for financial advisors. See [PRD.md](PRD.md) for the full spec.

## Architecture

```
┌─────────────────┐    /api    ┌───────────────────┐    OpenAI-compat    ┌──────────────┐
│  React + Vite   │ ─────────▶ │  FastAPI (Python) │ ─────────────────▶ │  Local LLM   │
│  Advisor UI     │            │  + suitability     │                   │  (Ollama)    │
└─────────────────┘            │    rules engine    │                   └──────────────┘
                                └────────┬──────────┘
                                         │ psycopg
                                         ▼
                                  ┌──────────────┐
                                  │  Postgres 16 │
                                  └──────────────┘
```

---

## Quick Start

Everything is wrapped in a Makefile. From the project root:

```bash
make deploy
```

That single command:
1. Verifies Ollama is running on your host and pulls the model if missing.
2. Builds and starts Postgres, backend, and frontend in Docker.
3. Waits for the stack to be healthy.
4. Prints the URLs.

Then open **http://localhost:5173**.

### Prerequisites
| Tool | Why |
|---|---|
| **Docker** + Docker Compose | runs Postgres, backend, frontend |
| **[Ollama](https://ollama.com/)** on the host | serves the local LLM the backend calls |
| (optional) Python 3.9+, Node 18+ | only needed for `make dev` (host-side dev) |

```bash
# one-time host setup
brew install ollama
ollama serve &
ollama pull gemma4:e2b   # or llama3.1:8b, qwen2.5:7b, etc.
```

---

## Make Targets

Run `make` (or `make help`) any time to see this list with colors.

### Deploy & stack control (Docker)

| Target | Description |
|---|---|
| `make deploy` | Build images, start full stack, run health checks, print URLs |
| `make up` | Start the stack (alias: `make start`) |
| `make down` | Stop containers, keep DB volume (alias: `make stop`) |
| `make restart` | Restart all services |
| `make build` | Build images |
| `make rebuild` | Rebuild images with `--no-cache` |
| `make logs` | Tail logs from every service |
| `make ps` | List running containers |

### Database

| Target | Description |
|---|---|
| `make db-up` | Start only Postgres (waits until healthy) |
| `make db-shell` | Open a `psql` shell |
| `make seed` | Load seed data (idempotent; alias for `db-seed`) |
| `make db-reset` | Wipe and reload all seed data |
| `make db-counts` | Row counts across all tables |
| `make db-tables` | List tables with sizes |

### Setup

| Target | Description |
|---|---|
| `make install` | Create backend venv + run `npm install` |
| `make install-backend` | Backend Python deps only |
| `make install-frontend` | Frontend npm deps only |

### Local dev (Postgres in Docker, app on host)

| Target | Description |
|---|---|
| `make dev` | Run backend + frontend on host in parallel (`make -j 2`) |
| `make dev-backend` | Just uvicorn with hot-reload on `:8000` |
| `make dev-frontend` | Just Vite on `:5173` |

### Diagnostics

| Target | Description |
|---|---|
| `make health` | Probe Postgres, backend, frontend, Ollama with ✓/✗ |
| `make ollama-check` | Verify Ollama is up; pull the model if missing |
| `make smoke` | Real end-to-end test — generates a recommendation and prints results |

### Cleanup

| Target | Description |
|---|---|
| `make clean` | Remove venv, `node_modules`, build outputs, generated JSON |
| `make nuke` | `clean` + drop the Postgres volume (**destructive**) |

### Overrides

Most targets read environment variables — override on the command line:

```bash
make deploy LLM_MODEL=qwen2.5:7b
make health PG_USER=otheruser PG_DB=otherdb
```

---

## Data layer

All customer, transaction, Q&A, product, audit, and feedback data lives in **Postgres** (port 5432). Schema in [`backend/db/schema.sql`](backend/db/schema.sql). Seeder in [`backend/app/seed_db.py`](backend/app/seed_db.py).

| Table | Rows (seed) | Notes |
|---|---|---|
| `customers` | 5 | name, segment, AUM, KYC tier, advisor, etc. |
| `holdings` | 19 | per-customer current portfolio breakdown |
| `transactions` | ~2,500 | 6 months of synthetic credit-card txns |
| `qa_sets` | 5 | financial-planning Q&A as JSONB |
| `products` | 12 | investment catalog (arrays for return band, tags, persona) |
| `audit_log` | grows | every recommendation run with full payload |
| `feedback` | grows | advisor accept/reject + reason |

The seeder is **idempotent** and runs automatically on backend startup if the DB is empty (`AUTO_SEED=true`). Force a reload anytime: `make db-reset`.

Quick poke:
```bash
make db-shell                # psql
make db-counts               # row totals
make smoke                   # generate a real recommendation
```

---

## Try It

1. Pick a customer in the sidebar.
2. Inspect spending signals + Q&A.
3. Click **Generate Recommendations** — backend runs:
   - Deterministic spending feature extraction
   - LLM goal/risk extraction from Q&A
   - Suitability rule filter (risk, KYC, liquidity, lock-in, ticket size)
   - LLM ranking with rationale and signals cited
4. Accept / reject products → logged to the `feedback` table.

---

## Configuring a different local LLM

Either pass it on the make command line:

```bash
make deploy LLM_MODEL=qwen2.5:7b
```

…or edit `backend/.env`:

```
LLM_BASE_URL=http://localhost:1234/v1   # e.g. LM Studio
LLM_API_KEY=anything
LLM_MODEL=your-local-model-name
```

Any server that speaks the OpenAI `/chat/completions` schema will work.

---

## Project Layout

```
SpendSense/
├── Makefile                    # all dev/deploy commands
├── docker-compose.yml          # postgres + backend + frontend
├── .env / .env.example         # compose-level config
├── PRD.md / PRD.docx           # product spec
│
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── .env / .env.example     # backend-level config
│   ├── db/
│   │   └── schema.sql          # DDL (auto-applied on first DB init)
│   ├── data/                   # generated seed JSON (gitignored)
│   └── app/
│       ├── main.py             # FastAPI routes + lifespan hook
│       ├── schemas.py          # Pydantic models (PRD Appendix A)
│       ├── recommender.py      # extract → suitability → LLM rank
│       ├── llm.py              # OpenAI-compat client + JSON extractor
│       ├── db.py               # psycopg connection pool
│       ├── store.py            # data access (Postgres)
│       ├── seed_db.py          # idempotent JSON → Postgres loader
│       └── data_gen.py         # synthetic data generator
│
└── frontend/
    ├── Dockerfile              # node build → nginx serve
    ├── nginx.conf              # SPA fallback + /api proxy
    ├── package.json            # React + Vite + Tailwind + recharts
    └── src/
        ├── App.jsx             # advisor console shell
        ├── components/         # TopBar, ClientList, Charts, Recommendations, ...
        └── lib/                # api client, formatters
```

---

## What's Next (Milestone 1+)

- Persistence for recommendations themselves (latest run per customer, retrievable without regenerating).
- Faithfulness check — verify each rationale's cited signals actually exist in the profile.
- Eval harness against a labeled golden set (PRD §C.3).
- Proposal builder PDF export.
- Dark mode for trading-floor environments.
