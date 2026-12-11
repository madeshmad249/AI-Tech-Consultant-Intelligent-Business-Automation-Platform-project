# AI_LOG.md — Engineering & AI Collaboration Log

## Five Useful Prompts Used During Development

1. **Architecture & Boundary Enforcement:**
   > "Design a three-service monorepo (`task1-knowledge-brain`, `task2-inbox-agent`, `task3-meeting-to-scope`) where Task 2 and Task 3 communicate with Task 1 strictly over REST (`POST /query`), sharing a configurable Claude adapter that explicitly labels Demo Mode whenever `ANTHROPIC_API_KEY` is absent."
2. **Table-Preserving Chunking & Hybrid Retrieval:**
   > "Implement an HTML extractor using BeautifulSoup that strips navigation/footers and converts tables into markdown, then chunk sections along heading boundaries while repeating table headers across split chunks and combining cosine vector similarity with BM25 keyword scoring."
3. **Inbox Governance & 20-Consecutive-Approval Engine:**
   > "Build a persistent SQLite state machine for customer email categories that increments a consecutive approval streak only on unmodified human approvals passing safety checks, unlocks autonomy eligibility at 20, resets on any edit or rejection, auto-suspends on quality drops, and permanently blocks refunds and complaints."
4. **Five-Agent Transcript-to-Proposal Orchestrator:**
   > "Create five typed Python agents (Transcript Analyst, Feasibility Agent calling Task 1 REST API, Scope Agent, Three-Point Estimation Agent, Proposal & Review Agent) with a baseline comparison engine detecting added, removed, modified, out-of-scope, deadline, and hour changes between Meeting A and Meeting C."
5. **Diagnostic Root-Cause Debugging on Windows:**
   > "Isolate why FastAPI `TestClient` and ChromaDB default initialization stalled in the local Windows sandbox, and replace blocking calls with `httpx.ASGITransport` and offline-safe embeddings while preserving full ASGI validation."

---

## Reviewed and Rejected AI-Generated Pattern

- **Rejected Pattern:** Using ChromaDB's default `DefaultEmbeddingFunction` alongside Starlette's `TestClient` with unconfigured telemetry inside the Windows sandboxed test suite.
- **Why It Was Rejected:**
  1. ChromaDB's `DefaultEmbeddingFunction` attempts an implicit network download of an ONNX model from HuggingFace on first collection access and sends anonymized telemetry, which fails or stalls in air-gapped/sandboxed environments and adds unnecessary cold-start latency.
  2. Starlette's `TestClient` spawns a background `anyio.from_thread.BlockingPortal` socketpair that blocks under Windows AppContainer sandbox network restrictions.
- **Replacement Implemented:** We wrote an offline-safe deterministic 256-dimensional word + character-trigram normalized embedding function (`compute_embedding` in `task1-knowledge-brain/retrieval/vector_store.py`) with `anonymized_telemetry=False` and SQL/NumPy cosine fallback, and tested the live FastAPI ASGI lifecycle cleanly via `httpx.ASGITransport`.
