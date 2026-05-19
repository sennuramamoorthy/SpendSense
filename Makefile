.DEFAULT_GOAL := help
SHELL := /bin/bash

# ---- paths ----
BACKEND_DIR  := backend
FRONTEND_DIR := frontend
VENV_NAME    := .venv
VENV         := $(BACKEND_DIR)/$(VENV_NAME)
PY           := $(VENV)/bin/python
PIP          := $(VENV)/bin/pip
UVICORN      := $(VENV)/bin/uvicorn

# ---- runtime ----
OLLAMA_HOST  := http://localhost:11434
LLM_MODEL   ?= gemma4:e2b
PG_USER     ?= spendsense
PG_DB       ?= spendsense

# ---- colors ----
B := \033[1;34m
G := \033[1;32m
Y := \033[1;33m
R := \033[1;31m
D := \033[2m
N := \033[0m

.PHONY: help install install-backend install-frontend \
        up down restart logs ps build rebuild stop start \
        db-up db-shell db-seed seed db-reset db-counts db-tables \
        dev dev-backend dev-frontend \
        health ollama-check smoke \
        deploy clean nuke

help: ## Show this help
	@printf "$(B)SpendSense$(N) — local make targets\n\n"
	@printf "  $(D)Setup$(N)\n"
	@grep -E '^(install[a-z-]*):.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "    $(G)%-18s$(N) %s\n",$$1,$$2}'
	@printf "\n  $(D)Stack (Docker)$(N)\n"
	@grep -E '^(up|down|restart|logs|ps|build|rebuild|stop|start|deploy):.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "    $(G)%-18s$(N) %s\n",$$1,$$2}'
	@printf "\n  $(D)Database$(N)\n"
	@grep -E '^(db-[a-z]+|seed):.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "    $(G)%-18s$(N) %s\n",$$1,$$2}'
	@printf "\n  $(D)Local dev (no Docker for app)$(N)\n"
	@grep -E '^(dev[a-z-]*):.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "    $(G)%-18s$(N) %s\n",$$1,$$2}'
	@printf "\n  $(D)Diagnostics$(N)\n"
	@grep -E '^(health|ollama-check|smoke):.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "    $(G)%-18s$(N) %s\n",$$1,$$2}'
	@printf "\n  $(D)Cleanup$(N)\n"
	@grep -E '^(clean|nuke):.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "    $(G)%-18s$(N) %s\n",$$1,$$2}'
	@printf "\n  Override model: $(Y)make deploy LLM_MODEL=qwen2.5:7b$(N)\n"

# ============================================================
# Setup
# ============================================================

install: install-backend install-frontend ## Install backend + frontend deps

install-backend: $(VENV)/.installed ## Install backend Python deps into venv

$(VENV)/.installed: $(BACKEND_DIR)/requirements.txt
	@printf "$(B)→ creating venv & installing backend deps$(N)\n"
	@python3 -m venv $(VENV)
	@$(PIP) install --upgrade pip > /dev/null
	@$(PIP) install -r $(BACKEND_DIR)/requirements.txt
	@touch $(VENV)/.installed
	@printf "$(G)✓ backend deps installed$(N)\n"

install-frontend: $(FRONTEND_DIR)/node_modules ## Install frontend npm deps

$(FRONTEND_DIR)/node_modules: $(FRONTEND_DIR)/package.json
	@printf "$(B)→ installing frontend deps$(N)\n"
	@cd $(FRONTEND_DIR) && npm install
	@printf "$(G)✓ frontend deps installed$(N)\n"

# ============================================================
# Docker stack
# ============================================================

up: ## Start full stack (postgres + backend + frontend) in Docker
	@printf "$(B)→ docker compose up$(N)\n"
	@docker compose up -d --build
	@$(MAKE) --no-print-directory _wait-stack
	@$(MAKE) --no-print-directory health

down: ## Stop all containers (keeps DB volume)
	@docker compose down

stop: down ## Alias for `down`
start: up   ## Alias for `up`

restart: ## Restart full stack
	@docker compose restart

logs: ## Tail logs from all services
	@docker compose logs -f --tail=100

ps: ## List running containers
	@docker compose ps

build: ## Build images
	@docker compose build

rebuild: ## Force-rebuild images (no cache)
	@docker compose build --no-cache

deploy: ollama-check ## Deploy locally: build images + start stack + verify
	@printf "$(B)→ deploying SpendSense locally (model: $(LLM_MODEL))$(N)\n"
	@docker compose up -d --build
	@$(MAKE) --no-print-directory _wait-stack
	@$(MAKE) --no-print-directory health
	@printf "\n$(G)✓ SpendSense is up$(N)\n"
	@printf "  Frontend  $(B)http://localhost:5173$(N)\n"
	@printf "  Backend   $(B)http://localhost:8000/docs$(N)\n"
	@printf "  Postgres  $(B)localhost:5432$(N) (user=$(PG_USER) db=$(PG_DB))\n"

_wait-stack:
	@printf "$(Y)→ waiting for services$(N)\n"
	@for i in $$(seq 1 30); do \
	   curl -fsS http://localhost:8000/health > /dev/null 2>&1 && break || sleep 1; \
	 done

# ============================================================
# Database
# ============================================================

db-up: ## Start only Postgres (useful for local dev)
	@docker compose up -d postgres
	@printf "$(Y)→ waiting for postgres$(N)\n"
	@for i in $$(seq 1 30); do \
	   docker exec spendsense-postgres pg_isready -U $(PG_USER) -d $(PG_DB) > /dev/null 2>&1 && break || sleep 1; \
	 done
	@printf "$(G)✓ postgres ready on :5432$(N)\n"

db-shell: ## Open psql shell
	@docker exec -it spendsense-postgres psql -U $(PG_USER) -d $(PG_DB)

db-seed: install-backend db-up ## Seed DB from JSON (idempotent)
	@printf "$(B)→ seeding database$(N)\n"
	@cd $(BACKEND_DIR) && $(VENV_NAME)/bin/python -m app.seed_db

seed: db-seed ## Alias for `db-seed`

db-reset: install-backend db-up ## Wipe & reload all seed data
	@printf "$(R)→ resetting + reseeding database$(N)\n"
	@cd $(BACKEND_DIR) && $(VENV_NAME)/bin/python -m app.seed_db --reset

db-counts: ## Show table row counts
	@docker exec spendsense-postgres psql -U $(PG_USER) -d $(PG_DB) -c "\
	  SELECT 'customers'    AS table, COUNT(*) FROM customers \
	  UNION ALL SELECT 'holdings',     COUNT(*) FROM holdings \
	  UNION ALL SELECT 'transactions', COUNT(*) FROM transactions \
	  UNION ALL SELECT 'qa_sets',      COUNT(*) FROM qa_sets \
	  UNION ALL SELECT 'products',     COUNT(*) FROM products \
	  UNION ALL SELECT 'audit_log',    COUNT(*) FROM audit_log \
	  UNION ALL SELECT 'feedback',     COUNT(*) FROM feedback;"

db-tables: ## List database tables with sizes
	@docker exec spendsense-postgres psql -U $(PG_USER) -d $(PG_DB) -c "\dt+"

# ============================================================
# Local dev (Postgres in Docker, app on host)
# ============================================================

dev: install db-up ollama-check ## Run backend + frontend on host (parallel)
	@printf "$(B)→ starting backend (:8000) and frontend (:5173) in parallel$(N)\n"
	@$(MAKE) -j 2 --no-print-directory dev-backend dev-frontend

dev-backend: install-backend db-up ## Run backend with hot-reload
	@printf "$(B)→ uvicorn $(D)(http://localhost:8000)$(N)\n"
	@cd $(BACKEND_DIR) && $(VENV_NAME)/bin/uvicorn app.main:app --reload --port 8000

dev-frontend: install-frontend ## Run vite dev server
	@printf "$(B)→ vite $(D)(http://localhost:5173)$(N)\n"
	@cd $(FRONTEND_DIR) && npm run dev

# ============================================================
# Diagnostics
# ============================================================

health: ## Probe all services
	@printf "$(B)→ health check$(N)\n"
	@printf "  postgres : "; docker exec spendsense-postgres pg_isready -U $(PG_USER) -d $(PG_DB) > /dev/null 2>&1 \
	    && printf "$(G)✓$(N)\n" || printf "$(R)✗$(N)\n"
	@printf "  backend  : "; curl -fsS http://localhost:8000/health 2> /dev/null \
	    | python3 -c "import json,sys;d=json.load(sys.stdin);print(f'$(G)✓$(N) ({d[\"customers\"]} customers, {d[\"products\"]} products)')" \
	    2> /dev/null || printf "$(R)✗ not reachable$(N)\n"
	@printf "  frontend : "; curl -fsSI http://localhost:5173 -o /dev/null \
	    && printf "$(G)✓$(N)\n" || printf "$(R)✗ not reachable$(N)\n"
	@printf "  ollama   : "; curl -fsS $(OLLAMA_HOST)/api/tags > /dev/null 2>&1 \
	    && printf "$(G)✓$(N) ($(OLLAMA_HOST))\n" || printf "$(R)✗ not running$(N)\n"

ollama-check: ## Verify Ollama is up and the model is pulled
	@curl -fsS $(OLLAMA_HOST)/api/tags > /dev/null 2>&1 \
	  || { printf "$(R)✗ Ollama not reachable at $(OLLAMA_HOST)$(N)\n  Start with: $(Y)ollama serve$(N)\n"; exit 1; }
	@curl -fsS $(OLLAMA_HOST)/api/tags | grep -q '"$(LLM_MODEL)"' \
	  || { printf "$(Y)⚠ model $(LLM_MODEL) not pulled — pulling now…$(N)\n"; ollama pull $(LLM_MODEL); }
	@printf "$(G)✓ ollama ready ($(LLM_MODEL))$(N)\n"

smoke: ## Quick end-to-end smoke test (login → dashboard → recommend)
	@printf "$(B)→ /health$(N)\n"
	@curl -s http://localhost:8000/health | python3 -m json.tool
	@printf "\n$(B)→ /auth/login$(N)\n"
	@TOKEN=$$(curl -s -X POST http://localhost:8000/auth/login \
	    -H 'Content-Type: application/json' \
	    -d '{"email":"kate.walsh@spendsense.bank","password":"demo1234"}' \
	  | python3 -c "import json,sys;print(json.load(sys.stdin)['access_token'])"); \
	printf "  $(G)✓$(N) token issued\n\n"; \
	printf "$(B)→ /me/dashboard (today's appointments)$(N)\n"; \
	curl -s -H "Authorization: Bearer $$TOKEN" http://localhost:8000/me/dashboard \
	  | python3 -c "import json,sys;d=json.load(sys.stdin);\
print(f'  banker: {d[\"banker\"][\"name\"]} ({d[\"banker\"][\"title\"]})');\
print(f'  appts_today={d[\"kpis\"][\"appointments_today\"]} client_meetings={d[\"kpis\"][\"client_meetings_today\"]} aum_today=\$${d[\"kpis\"][\"aum_today\"]:,.0f}');\
[print(f'    {a[\"scheduled_at\"][11:16]}  {a[\"title\"]}') for a in d['today']]"; \
	printf "\n$(B)→ POST /customers/cust_001/recommend$(N)\n"; \
	curl -s -X POST -H "Authorization: Bearer $$TOKEN" http://localhost:8000/customers/cust_001/recommend \
	  | python3 -c "import json,sys;d=json.load(sys.stdin);\
print(f'  recs={len(d[\"recommendations\"])} filtered={len(d[\"filtered_out\"])}');\
[print(f'    #{r[\"rank\"]} {r[\"product_id\"]:<22} score={r[\"score\"]:.2f}') for r in d['recommendations']]"

# ============================================================
# Cleanup
# ============================================================

clean: ## Remove venv, node_modules, build artifacts
	@printf "$(Y)→ removing local artifacts$(N)\n"
	@rm -rf $(VENV) $(FRONTEND_DIR)/node_modules $(FRONTEND_DIR)/dist $(BACKEND_DIR)/data/*.json
	@find . -name "__pycache__" -type d -exec rm -rf {} + 2> /dev/null || true
	@printf "$(G)✓ cleaned$(N)\n"

nuke: clean ## DESTRUCTIVE: stop containers + drop database volume
	@printf "$(R)→ destroying containers and DB volume$(N)\n"
	@docker compose down -v
	@printf "$(G)✓ nuked$(N)\n"
