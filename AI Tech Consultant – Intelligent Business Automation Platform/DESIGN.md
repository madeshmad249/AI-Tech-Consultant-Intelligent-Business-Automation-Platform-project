# DESIGN.md — AI Tech Consultant Platform Architecture

## 1. Business Problem

Software and SaaS consulting teams supporting platforms like Brilliant Directories face three recurring operational bottlenecks:
1. **Fragmented Product Knowledge:** Support articles, configuration tables, and UI screenshots change continuously, causing inconsistent manual answers and missed feature limitations.
2. **High-Volume Customer Email Triage:** Support and consulting inboxes mix safe how-to questions with high-risk refund demands, GDPR complaints, and custom project quotes where unauthorized commitments create financial and legal liability.
3. **Slow Discovery-to-Proposal Turnaround:** Turning multi-speaker meeting transcripts into validated requirements, feasibility checks, three-point estimates, and follow-up change orders normally takes days of manual synthesis.

**AI Tech Consultant** solves all three problems in one integrated, human-in-the-loop platform where a single **Knowledge Brain** acts as the source of truth for both customer email drafting and technical feasibility scoping.

---

## 2. System Architecture Diagram

```mermaid
flowchart LR
    UI["Next.js 18-Screen SaaS UI (:3000)"] --> T2API["Task 2 Next.js API Routes (/api/*)"]
    UI -->|/api/proxy/kb| T1["Task 1: Knowledge Brain FastAPI (:8001)"]
    UI -->|/api/proxy/scope| T3["Task 3: Meeting-to-Scope FastAPI (:8003)"]

    T2API -->|POST /query| T1
    T3 -->|POST /query (Agent 2)| T1

    T1 --> Sitemap["Async Sitemap Crawler + BS4 + Vision"]
    T1 --> Chroma["ChromaDB + SQLite/Postgres"]
    T1 --> Sched["APScheduler Daily Sync"]

    T2API --> T2DB["SQLite / Postgres (Emails, Feedback, 20-Streak)"]
    T3 --> T3DB["SQLite / Postgres (Transcripts, SOW, Proposals, Diffs)"]

    T1 -.-> Claude["Claude API Adapter (Live or Explicit Demo Mode)"]
    T2API -.-> Claude
    T3 -.-> Claude
```

---

## 3. Three-Task Integration Contract

- **Single Source of Truth:** Only Task 1 (`task1-knowledge-brain`) crawls `https://support.brilliantdirectories.com/support/sitemap.xml`, extracts HTML/tables/screenshots, chunks documents, runs hybrid retrieval, and stores human-approved escalation resolutions.
- **Task 2 Integration (`src/knowledge-client/client.ts`):** Calls `POST ${TASK1_URL}/query` with an `AbortController` timeout and validates responses using Zod (`KnowledgeQueryResultSchema`). Network failures, timeouts, invalid payloads, and `insufficient_evidence: true` are handled distinctly—Task 2 never fabricates product facts when Task 1 is unreachable.
- **Task 3 Integration (`app/kb_client.py`):** Agent 2 (Product Feasibility Agent) calls `POST ${TASK1_URL}/query` for each extracted requirement. If Task 1 returns insufficient evidence or is unavailable, Agent 2 classifies the requirement as `needs_clarification` and explicitly documents that missing documentation does not imply technical impossibility.

---

## 4. Agent Responsibilities

### Task 1 Agents & Pipelines
- **Ingestion Pipeline (`ingestion/pipeline.py`):** Downloads XML sitemaps asynchronously, resolves nested sitemaps, deduplicates URLs, computes SHA-256 content hashes, diffs against the database manifest (`added`, `modified`, `unchanged`, `removed`), rate-limits requests, retries with exponential backoff, isolates individual page errors, and supports resuming interrupted runs via `resume_run_id`.
- **Multimodal Vision (`multimodal/vision.py`):** Extracts article images, invokes Claude Vision via `ClaudeAdapter.analyze_image`, and records visible UI labels/menus while explicitly refusing to invent obscured details.
- **RAG Chatbot (`retrieval/rag.py`):** Sanitizes untrusted chunks/queries against prompt injection, runs hybrid semantic + BM25 retrieval + reranking, searches both article chunks and human-approved `KnowledgeRecord` entries, and automatically creates `EscalationTicket` records when evidence is insufficient.

### Task 2 Inbox Agent
- **Classifier & Drafter (`src/services/inbox_agent.ts`):** Classifies emails into 7 categories (`how_to`, `troubleshooting`, `project_request`, `refund_cancellation`, `complaint`, `quote_request`, `follow_up`), extracts intent/urgency/sentiment/risk, sanitizes prompt injections, queries Task 1, drafts tone-configured responses validated by Zod, and enforces commercial/refund safety rules.
- **20-Consecutive-Approval Engine (`src/feedback/learning.ts`):** Tracks consecutive unmodified human approvals per category. Reaching 20 unlocks eligibility for administrator opt-in; any edit, rejection, or safety flag resets the streak to 0 and can auto-suspend autonomy if quality drops. `refund_cancellation` and `complaint` are permanently locked to human approval.

### Task 3 Five-Agent System
1. **Agent 1 — Transcript Analyst (`agents/transcript_analyst.py`):** Extracts requirements, decisions, constraints, client commitments, missing information, and contradictions while preserving speakers, timestamps, and verbatim source passages.
2. **Agent 2 — Product Feasibility Agent (`agents/feasibility_agent.py`):** Queries Task 1 `/query` per requirement and classifies into `existing_configuration`, `existing_feature_with_limitations`, `potential_custom_development`, or `needs_clarification`.
3. **Agent 3 — Scope Agent (`agents/scope_agent.py`):** Produces deliverables, exclusions, labeled `[AI Assumption]` items, dependencies, acceptance criteria, client responsibilities, risks, and open questions.
4. **Agent 4 — Estimation Agent (`agents/estimation_agent.py`):** Breaks active requirements into tasks with Low/Likely/High hours, reasoning, dependencies, confidence, and configurable rate/currency ranges.
5. **Agent 5 — Proposal & Review Agent (`agents/proposal_agent.py`):** Synthesizes executive summary, milestones, pricing assumptions, and consistency checks. Sending is blocked (`HTTP 403`) until human approval is recorded.

---

## 5. Database & Storage Choices

- **Relational Persistence:** SQLAlchemy ORM (Task 1 & Task 3) and `node:sqlite` (Task 2) allow zero-configuration local execution with SQLite while Docker Compose runs PostgreSQL 16 (`pgvector/pgvector:pg16`) via `DATABASE_URL`.
- **Vector Storage:** ChromaDB (`chromadb`) stores chunk embeddings (`256`-dim deterministic semantic + character-trigram vectors) with an automatic SQL/NumPy cosine fallback so hybrid retrieval never fails if an external Chroma server is offline or HuggingFace model downloads are blocked.

---

## 6. Model Adapter & Selection Decisions

- **Unified Adapter (`shared/python_common/claude_adapter.py` & `task2-inbox-agent/src/services/claude_adapter.ts`):** Supports runtime switching between `claude-sonnet-4-20250514` (higher reasoning quality for complex multi-agent scoping/RAG) and `claude-3-5-haiku-20241022` (lower latency/cost for email triage).
- **Explicit Demo Mode:** When `ANTHROPIC_API_KEY` is absent or `LLM_MODE=demo`, adapters execute deterministic fallback builders, return `is_demo: true`, and surface clear UI/API badges so mock responses are never misrepresented as live Claude outputs.

---

## 7. Security & Reliability Measures

- Server-side credential isolation (`ANTHROPIC_API_KEY` is never exposed to the browser; `src/app/api/settings/route.ts` only returns a boolean flag).
- Prompt-injection detection and neutralization across retrieved Knowledge Brain chunks, customer emails, and meeting transcripts.
- Zod & Pydantic strict schema validation on all API boundaries.
- Upload file extension (`.txt`, `.md`, `.pdf`, `.docx`) and size (`MAX_UPLOAD_MB=10`) validation.
- Mandatory human approval gates on refunds, complaints, high-risk emails, and outgoing proposals.

---

## 8. Features Implemented, Deferred & Limitations

### Implemented
- All 3 integrated services, REST APIs, persistent DBs, APScheduler daily sync, 50-email dataset, 3 role-played transcripts (Meetings A, B, C), scope-diff engine, 20-consecutive-approval governance, prompt versioning/rollback/regression checks, 18-screen Next.js dashboard, Docker Compose, unit tests, and 24-case evaluation suites per task.

### Deferred / Limitations
- **Live Anthropic API Runs:** No `ANTHROPIC_API_KEY` was present in the build environment; therefore live Claude vs. Haiku accuracy/cost measurements are marked `PENDING` until a credential is supplied, while deterministic Demo Mode evaluations are fully executed.
- **Email & Proposal Delivery:** Outgoing SMTP/SendGrid dispatch is implemented as a clearly labeled simulation (`sent_simulated: true`).
- **Live Sitemap Access in Offline Sandboxes:** When `support.brilliantdirectories.com` is unreachable, `source_mode="auto"` falls back to a 12-article Brilliant Directories seed corpus (`offline_seed`); setting `source_mode="live"` forces live sitemap crawling.

### Next Steps
1. Provide `ANTHROPIC_API_KEY` in `.env` and re-run the 3 evaluation scripts to capture live Sonnet 4 vs. Haiku 3.5 benchmarks.
2. Run `POST /ingestion/run` with `source_mode="live"` and `full_crawl=true` in an internet-connected environment to index the complete Brilliant Directories support portal.
3. Connect OAuth/SMTP credentials for production email ingestion and dispatch.
