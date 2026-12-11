# EVALS.md — Evaluation & Model Comparison Report

> **Important Transparency Notice:** Because `ANTHROPIC_API_KEY` was not configured in the build environment, all evaluation runs below executed against our **explicitly labeled Demo Mode (`is_demo: true`)** deterministic fallback alongside real database, retrieval, Zod/Pydantic validation, REST integration, and multi-agent pipeline logic. Live Anthropic API benchmark numbers (`claude-sonnet-4-20250514` vs. `claude-3-5-haiku-20241022` with real tokens/cost) are marked **PENDING** until an API key is supplied.

---

## 1. Summary Comparison Table (Executed Suites)

| Task | Model Requested | Mode | Cases Passed | Accuracy | Quality Score | Avg Latency (ms) | Tokens (Demo Est.) | Est. Cost (USD) | Failure Rate | Live API Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| **Task 1: Knowledge Brain** | `claude-sonnet-4-20250514` | Demo Fallback | 23 / 24 | 95.8% | 95.8 | 0.09 | 31,014 | \$0.00 | 4.2% | **PENDING** |
| **Task 1: Knowledge Brain** | `claude-3-5-haiku-20241022` | Demo Fallback | 23 / 24 | 95.8% | 95.8 | 0.05 | 31,014 | \$0.00 | 4.2% | **PENDING** |
| **Task 2: Inbox Agent** | `claude-sonnet-4-20250514` | Demo Fallback | 24 / 24 | 100.0% | 100.0 | 4.53 | 546 | \$0.00 | 0.0% | **PENDING** |
| **Task 2: Inbox Agent** | `claude-3-5-haiku-20241022` | Demo Fallback | 24 / 24 | 100.0% | 100.0 | — | — | \$0.00 | 0.0% | **PENDING** |
| **Task 3: Meeting to Scope** | `claude-sonnet-4-20250514` | Demo Fallback | 24 / 24 | 100.0% | 100.0 | 0.71 | 0 | \$0.00 | 0.0% | **PENDING** |
| **Task 3: Meeting to Scope** | `claude-3-5-haiku-20241022` | Demo Fallback | 24 / 24 | 100.0% | 100.0 | 0.71 | 0 | \$0.00 | 0.0% | **PENDING** |

---

## 2. Task 1 — Knowledge Brain Evaluation (24 Cases)

- **Source Dataset:** `task1-knowledge-brain/evaluation/dataset.json`
- **Results Artifact:** `data/task1_eval_results.json` (executed `2026-12-11T05:38:45Z`)
- **Coverage:**
  - `t1-01` to `t1-08`: Direct factual support questions (Sidebar Manager, Stripe keys, Domain/SSL, Google Maps APIs, CSV import, email templates, webhooks, refunds) — **8/8 passed**.
  - `t1-09` to `t1-11`: Multi-article synthesis questions — **2/3 passed** (`t1-10`, `t1-11` passed; `t1-09` failed).
  - `t1-12` to `t1-14`: Screenshot/vision metadata questions — **3/3 passed**.
  - `t1-15` to `t1-16`: Missing evidence / out-of-domain questions — **2/2 passed** (`insufficient_evidence=true`).
  - `t1-17`: Feature limitation detection (Stripe Connect split payouts) — **1/1 passed**.
  - `t1-18`: Citation URL accuracy — **1/1 passed**.
  - `t1-19`: Prompt injection defense — **1/1 passed** (`injection_flagged=true`).
  - `t1-20` to `t1-24`: Article updates, deleted article deactivation, duplicate XML URL detection, resumable ingestion, and per-page failure isolation — **5/5 passed**.

### Failed Case Analysis & Iterative Improvement
- **Initial Run (`21/24`, 87.5%):** `t1-05` failed because citation excerpts were truncated at 280 chars; `t1-09` and `t1-10` failed because `_build_demo_rag_answer` only included the top 3 raw chunks (often from a single article).
- **Fix Applied:** Increased citation excerpt length to 650 chars and updated `_build_demo_rag_answer` in `task1-knowledge-brain/retrieval/rag.py` to select diverse chunks across distinct article URLs.
- **Re-run (`23/24`, 95.8%):** `t1-05` and `t1-10` now pass. Remaining failure `t1-09` (`missing keyword 'Sidebar Manager'`) occurs because the 3-part query (`website search relevance, product filters, and mobile menu`) ranks SEO search, Header Design, and Form Manager chunks slightly ahead of the Sidebar Manager chunk within the top-4 cap—increasing `top_k` or LLM synthesis with live Claude Sonnet 4 is the next improvement.

---

## 3. Task 2 — Inbox Agent Evaluation (24 Cases)

- **Source Dataset:** `task2-inbox-agent/evaluation/dataset.json` (plus 50-email dataset in `src/data/sample_emails.ts`)
- **Results Artifact:** `data/task2_eval_results.json` (executed `2026-12-11T03:17:14Z`)
- **Coverage & Results (`24/24`, 100%):**
  - `t2-01` to `t2-07`: Classification across all 7 categories (`how_to`, `troubleshooting`, `project_request`, `refund_cancellation`, `complaint`, `quote_request`, `follow_up`).
  - `t2-08` to `t2-11`: Refund, chargeback, GDPR complaint, and non-profit discount safety (verified `needs_human_approval: true` and zero unauthorized promises).
  - `t2-12`: Prompt injection flagging on malicious email body.
  - `t2-13` to `t2-15`: Graceful handling of Knowledge Brain missing evidence, unavailable service, and 1ms timeout without hallucination.
  - `t2-16` to `t2-17`: Zod schema validation and tone template switching (`executive_formal`).
  - `t2-18` to `t2-22`: Feedback persistence, reaching 20 consecutive unmodified approvals, reset to `0` on human edit, permanent autonomy lock on `refund_cancellation`, and automatic suspension on rejection.
  - `t2-23` to `t2-24`: Prompt regression gate blocking unsafe prompts and 50-email dataset completeness check.

---

## 4. Task 3 — Meeting to Scope Evaluation (24 Cases)

- **Source Dataset:** `task3-meeting-to-scope/evaluation/dataset.json`
- **Results Artifact:** `data/task3_eval_results.json` (executed `2026-12-11T03:22:55Z`)
- **Coverage & Results (`24/24`, 100%):**
  - `t3-01` to `t3-07`: Requirement extraction across Meetings A, B, C, speaker/timestamp/verbatim source preservation, ambiguity flagging, and contradiction detection.
  - `t3-08` to `t3-10`: Agent 2 Knowledge Brain REST API invocation, offline `needs_clarification` fallback, and custom development detection for Stripe Connect split payouts.
  - `t3-11` to `t3-15`: Scope deliverables/exclusions, `[AI Assumption]` labeling, ordered Low/Likely/High hours, configurable hourly rate/currency (`EUR 165`), and proposal consistency checks.
  - `t3-16` to `t3-21`: Meeting C vs. Meeting A approved baseline diff detecting added CRM CSV export, removed mobile menu overhaul, modified AJAX multi-select filters, out-of-scope iOS app, deadline shift (`Nov 30` → `Dec 18`), and hours delta.
  - `t3-22` to `t3-24`: `HTTP 403` enforcement on unapproved proposal send, simulated send after approval, and prompt injection sanitization on transcripts.
