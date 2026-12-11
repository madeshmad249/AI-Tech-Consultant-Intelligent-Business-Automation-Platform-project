# AI Tech Consultant — Intelligent Business Automation Platform

Complete monorepo implementing three integrated AI systems for SaaS consulting and support operations, powered by configurable Anthropic Claude models (with explicit Demo Mode fallback when `ANTHROPIC_API_KEY` is omitted).

## Architecture

- **Task 1 — Knowledge Brain (`task1-knowledge-brain`, FastAPI :8001):** Async XML sitemap crawler, BeautifulSoup HTML extractor, Claude Vision screenshot analysis, heading/table-aware chunking, ChromaDB + SQLite/PostgreSQL hybrid retrieval, RAG chatbot with citations and prompt-injection defense, human escalation tickets, and APScheduler daily sync.
- **Task 2 — Inbox Agent & 18-Screen SaaS UI (`task2-inbox-agent`, Next.js :3000):** Strict TypeScript + Zod pipeline over 50 realistic customer emails, REST integration with Task 1 `/query`, safety guardrails, human approval workflow, persistent feedback/prompt regression checks, and the 20-consecutive-approval autonomy engine.
- **Task 3 — Meeting to Scope (`task3-meeting-to-scope`, FastAPI :8003):** 5-agent orchestrator (Transcript Analyst → Product Feasibility via Task 1 REST API → Scope Agent → Estimation Agent → Proposal & Review Agent), TXT/PDF/DOCX upload, Meeting C vs. Meeting A approved-baseline scope diff, and human approval gating.

> **Architectural Rule:** Task 2 and Task 3 query Task 1 exclusively over HTTP REST (`POST /query`); retrieval and RAG logic is never duplicated.

## Requirements

- Python 3.12+ & Node.js 22+ (or Docker & Docker Compose)
- Optional: `ANTHROPIC_API_KEY` for live Claude Sonnet 4 / Haiku 3.5 calls (without it, all services run in explicitly labeled **Demo Mode**).

## Environment Configuration

```bash
cp .env.example .env
# Optionally set ANTHROPIC_API_KEY=sk-ant-... in .env
```

## One-Command Startup (Docker Compose)

```bash
docker compose up --build
```

Starts `postgres` (pgvector), `chromadb`, `task1-knowledge-brain` (`:8001`), `task3-meeting-to-scope` (`:8003`), and `task2-inbox-agent` (`:3000`). Open `http://localhost:3000`.

## Local Installation & Running Services Individually

```bash
# 1. Python virtual environment (shared across Task 1 & Task 3)
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
pip install -r task1-knowledge-brain/requirements.txt -r task3-meeting-to-scope/requirements.txt

# 2. Start Task 1 & Task 3
uvicorn main:app --app-dir task1-knowledge-brain --port 8001
uvicorn main:app --app-dir task3-meeting-to-scope --port 8003

# 3. Start Task 2 & Frontend
cd task2-inbox-agent && npm install && npm run dev
```

## Testing & Evaluation Instructions

```bash
# Unit & integration tests
.venv/Scripts/python -m pytest task1-knowledge-brain/tests/test_task1.py -v
.venv/Scripts/python -m pytest task3-meeting-to-scope/tests/test_task3.py -v
cd task2-inbox-agent && npm test && npm run typecheck

# Evaluation suites (24 cases per task)
.venv/Scripts/python task1-knowledge-brain/evaluation/run_evals.py
.venv/Scripts/python task3-meeting-to-scope/evaluation/run_evals.py
cd task2-inbox-agent && npm run eval
```
