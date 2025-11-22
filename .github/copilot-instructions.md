## Purpose

Short, codebase-specific guidance for AI coding agents working on RealEstateIntel.
This file highlights the architecture, developer workflows, repo conventions, and integration touchpoints discovered in the codebase so agents can be productive immediately.

## Big picture (what to know first)

- Microservices architecture (all Python services except `report-service` and `api-gateway` which are C#):
  - `ingestion-scraper-service` — scrapes marketplaces (Playwright async scrapers).
  - `data-enrichment-service` — Kafka consumer/producer; geocoding & municipal enrichment (`enrichers/`).
  - `valuation-service` — classical ML valuation (FastAPI) running on port 8000.
  - `agent-orchestrator-service` — RAG + MCP orchestration; uses OpenAI GPT-4 for synthesis (FastAPI port 8001).
  - `frontend` — React + Vite; talks to API gateway/frontend endpoints.

## Core patterns & important constraints

- LLM usage is restricted: only in `agent-orchestrator-service` and purpose-limited — LLMs synthesize and explain ML outputs. Never replace ML numeric predictions with LLM outputs.
- Valuation logic is deterministic ML (no LLM). See `src/services/valuation-service/*` for models and `main.py` endpoints.
- RAG uses ChromaDB and OpenAI embeddings in `src/services/agent-orchestrator-service/rag/vector_store.py`. Env var `CHROMA_PERSIST_DIR` controls persistence.
- Kafka topics are explicit in `data-enrichment-service/README.md`: `listings.raw`, `listings.normalized`, `listings.dlq`. The enrichment service commits offsets manually.
- Deduplication uses Redis in `ingestion-scraper-service/deduplication.py` with key prefix `listing:seen:` and 7-day TTL.

## Dev workflows and concrete commands (discoverable from repo files)

- Python services: install deps then run with Uvicorn as described in each service README.
  - Example: run valuation service: `cd src/services/valuation-service && pip install -r requirements.txt && uvicorn main:app --host 0.0.0.0 --port 8000`.
  - Agent orchestrator: port 8001 (`src/services/agent-orchestrator-service/main.py`). Ensure `OPENAI_API_KEY` and `VALUATION_SERVICE_URL` are set.
- Frontend: `cd src/frontend && npm install && npm run dev` (uses Vite). `package.json` scripts: `dev`, `build`, `preview`.
- Tests: `pytest` in each service (each service has a `tests/` directory and README with `pytest tests/`).
- Docker: each service provides a `Dockerfile` (build and run patterns are in service READMEs).

## Integration & environment variables to respect

- `OPENAI_API_KEY` — required by `agent-orchestrator-service` and RAG embeddings.
- `VALUATION_SERVICE_URL` — agent-orchestrator calls valuation via this URL (MCP tool pattern).
- `CHROMA_PERSIST_DIR` — where ChromaDB stores vectors.
- `KAFKA_BROKER`, `REDIS_HOST`, `REDIS_PORT` — used by enrichment and deduplication.

## File & code pointers (where to look first for change impact)

- Agent orchestration and RAG: `src/services/agent-orchestrator-service/main.py`, `agent/investment_agent.py`, `rag/vector_store.py`.
- Valuation logic and API: `src/services/valuation-service/main.py`, `models/linear_regression_model.py`, `models/time_series_model.py`.
- Data enrichment pipeline: `src/services/data-enrichment-service/main.py`, `enrichers/`.
- Scrapers (async Playwright): `src/services/ingestion-scraper-service/scrapers/*.py` and dedup in `deduplication.py`.

## Safe editing rules (do not assume external systems are available)

- When changing agent logic, preserve the explicit separation: call valuation service for numeric predictions and query RAG for evidence; do not embed numeric prediction logic into LLM prompts.
- Add feature flags or environment toggles when introducing heavier LLM calls or external API usage (token costs & safety).
- Tests: mock external services (OpenAI, ChromaDB, Kafka, Redis) rather than requiring live infra.

## Quick examples agents can use when editing or testing

- To call the valuation API (from code or tests): POST JSON to `/valuation/predict` on port 8000.
- To run a local RAG query for debugging: use `POST /rag/query?query=...` on the agent orchestrator (port 8001).

## Purpose

Short, codebase-specific guidance for AI coding agents working on RealEstateIntel. This file highlights architecture, developer workflows, repo conventions, and integration touchpoints so agents can be productive immediately.

## Big picture (what to know first)

- Microservices architecture — most services are Python; `report-service` and `api-gateway` are C#.
  - `src/services/ingestion-scraper-service`: Playwright async scrapers (Yad2, Madlan).
  - `src/services/data-enrichment-service`: Kafka consumer/producer; geocoding & municipal enrichment (`enrichers/`).
  - `src/services/valuation-service`: Deterministic ML valuation (FastAPI) — port 8000.
  - `src/services/agent-orchestrator-service`: RAG + MCP orchestration; OpenAI for synthesis (FastAPI) — port 8001.
  - `src/frontend`: React + Vite; talks to `api-gateway`.

## Core patterns & important constraints

- LLM usage is limited to `agent-orchestrator-service`: only for synthesis and explanation. Do NOT use LLMs for numeric predictions — call the valuation service instead.
- Valuation logic is deterministic ML (no LLM). See `src/services/valuation-service/main.py` and `models/`.
- RAG uses ChromaDB + OpenAI embeddings in `src/services/agent-orchestrator-service/rag/vector_store.py`. Respect `CHROMA_PERSIST_DIR` for persistence.
- Kafka topics (data-enrichment): `listings.raw` → `listings.normalized`; failures go to `listings.dlq`. Consumer uses manual offset commits.
- Redis deduplication in `src/services/ingestion-scraper-service/deduplication.py` uses key prefix `listing:seen:` and a 7-day TTL.

## Dev workflows & concrete commands

- Run a Python service (example: valuation):
  ```powershell
  cd src/services/valuation-service
  pip install -r requirements.txt
  uvicorn main:app --host 0.0.0.0 --port 8000
  ```
- Agent orchestrator (requires `OPENAI_API_KEY` and `VALUATION_SERVICE_URL`):
  ```powershell
  cd src/services/agent-orchestrator-service
  pip install -r requirements.txt
  uvicorn main:app --host 0.0.0.0 --port 8001
  ```
- Frontend (Vite):
  ```powershell
  cd src/frontend
  npm install
  npm run dev
  ```
- Tests: `pytest tests/` in the service folder. Each service has unit tests that mock external dependencies where possible.

## Integration & environment variables to respect

- `OPENAI_API_KEY` — required by `agent-orchestrator-service` and for embeddings.
- `VALUATION_SERVICE_URL` — used by the agent orchestrator to call ML predictions.
- `CHROMA_PERSIST_DIR` — ChromaDB persistence directory.
- `KAFKA_BROKER`, `REDIS_HOST`, `REDIS_PORT` — used by enrichment and deduplication services.

## File & code pointers (where to look first for change impact)

- Agent orchestrator & RAG: `src/services/agent-orchestrator-service/main.py`, `agent/investment_agent.py`, `rag/vector_store.py`.
- Valuation: `src/services/valuation-service/main.py`, `models/linear_regression_model.py`, `models/time_series_model.py`.
- Enrichment: `src/services/data-enrichment-service/main.py`, `enrichers/`.
- Scrapers: `src/services/ingestion-scraper-service/scrapers/*.py` and `deduplication.py`.

## Safe editing rules (do not assume external systems are available)

- Preserve architectural boundaries: call the valuation API for numeric predictions; do not have the agent LLM produce numbers that replace ML outputs.
- Introduce feature flags or env toggles when adding heavier LLM usage or external API calls (cost and safety control).
- Tests should mock external services (OpenAI, ChromaDB, Kafka, Redis). Avoid requiring live infra in unit tests.

## Short mocking examples (use in service tests)

- Mocking OpenAI / embeddings (pytest + monkeypatch):

  ```python
  # tests/conftest.py
  import os
  import pytest

  @pytest.fixture(autouse=True)
  def fake_openai(monkeypatch):
      monkeypatch.setenv('OPENAI_API_KEY', 'test')
      class DummyEmb:
          def embed_query(self, q):
              return [0.0]*768
      # Import path depends on how tests import the module; adjust if needed
      monkeypatch.setattr('src.services.agent-orchestrator-service.rag.vector_store.OpenAIEmbeddings', lambda api_key=None: DummyEmb(), raising=False)
      yield
  ```

- Mock Valuation service calls in agent tests (use `responses` or `httpx.MockTransport`) to return deterministic JSON for `/valuation/predict`.

## What this file does NOT cover

- CI pipeline details and secrets management. If you need Actions guidance, inspect or add workflows under `.github/workflows/` and prefer mocking OpenAI/Chroma there.

If anything is unclear or you want CI/test snippets expanded, tell me which parts to flesh out next.
