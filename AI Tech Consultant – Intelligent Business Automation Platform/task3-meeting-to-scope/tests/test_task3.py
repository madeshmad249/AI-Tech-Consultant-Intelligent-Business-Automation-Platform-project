from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import httpx
import pytest

TASK3_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = TASK3_DIR.parent
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(TASK3_DIR))

from app.db import init_db
from main import app, lifespan


class ASGIClient:
    def __init__(self, target_app, lifespan_cm):
        self._app = target_app
        self._lifespan_cm = lifespan_cm
        self._loop = asyncio.new_event_loop()
        self._client = None
        self._ls = None

    def __enter__(self):
        async def _enter():
            self._ls = self._lifespan_cm(self._app)
            await self._ls.__aenter__()
            self._client = httpx.AsyncClient(
                transport=httpx.ASGITransport(app=self._app), base_url="http://test"
            )
            await self._client.__aenter__()

        self._loop.run_until_complete(_enter())
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        async def _exit():
            if self._client:
                await self._client.__aexit__(exc_type, exc_val, exc_tb)
            if self._ls:
                await self._ls.__aexit__(exc_type, exc_val, exc_tb)

        self._loop.run_until_complete(_exit())
        self._loop.close()

    def get(self, url: str, **kwargs):
        return self._loop.run_until_complete(self._client.get(url, **kwargs))

    def post(self, url: str, **kwargs):
        return self._loop.run_until_complete(self._client.post(url, **kwargs))


@pytest.fixture(scope="module")
def client():
    init_db()
    with ASGIClient(app, lifespan) as c:
        yield c


def test_health_and_seeded_samples(client: ASGIClient):
    h = client.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "healthy"
    assert h.json()["transcripts_count"] >= 3

    t_list = client.get("/transcripts").json()
    labels = {t["meeting_label"] for t in t_list}
    assert {"meeting_a", "meeting_b", "meeting_c"}.issubset(labels)


def test_five_agent_pipeline_and_approval_restriction(client: ASGIClient):
    t_list = client.get("/transcripts").json()
    ma = next(t for t in t_list if t["meeting_label"] == "meeting_a")
    mc = next(t for t in t_list if t["meeting_label"] == "meeting_c")

    proc_a = client.post(f"/transcripts/{ma['id']}/process", json={"hourly_rate": 150.0, "currency": "USD"})
    assert proc_a.status_code == 200
    pa = proc_a.json()
    assert pa["requirements_count"] >= 3
    assert pa["total_likely_hours"] > 0
    assert pa["approval_status"] == "pending_review"

    # Unapproved proposal must be blocked from sending
    blocked = client.post(f"/proposals/{pa['proposal_id']}/send", json={"recipient_email": "client@example.com"})
    assert blocked.status_code == 403

    # Approve baseline
    appr = client.post(
        f"/proposals/{pa['proposal_id']}/approve",
        json={"reviewer_name": "Lead Architect", "decision": "approved", "notes": "Looks solid", "mark_as_approved_baseline": True},
    )
    assert appr.status_code == 200
    assert appr.json()["approval_status"] == "approved"

    # Approved proposal can now be sent (simulated)
    sent = client.post(f"/proposals/{pa['proposal_id']}/send", json={"recipient_email": "client@example.com"})
    assert sent.status_code == 200
    assert sent.json()["simulated"] is True

    # Process Meeting C and compare against approved Meeting A baseline
    proc_c = client.post(f"/transcripts/{mc['id']}/process", json={"hourly_rate": 150.0, "currency": "USD"})
    assert proc_c.status_code == 200

    diff = client.post(
        "/scope/compare",
        json={"baseline_transcript_id": ma["id"], "followup_transcript_id": mc["id"]},
    )
    assert diff.status_code == 200
    d = diff.json()
    assert len(d["added_requirements"]) >= 1
    assert len(d["removed_requirements"]) >= 1
    assert len(d["modified_requirements"]) >= 1
    assert len(d["out_of_scope_requests"]) >= 1
    assert d["deadline_change"]["changed"] is True


def test_txt_upload_validation(client: ASGIClient):
    res = client.post(
        "/transcripts/upload",
        data={"title": "Uploaded Call", "client_name": "Acme", "meeting_label": "custom"},
        files={"file": ("call.txt", b"[00:05] Client: We need better search and filter options on our directory.", "text/plain")},
    )
    assert res.status_code == 200
    assert res.json()["chunk_count"] >= 1

    bad = client.post(
        "/transcripts/upload",
        data={"title": "Bad File", "client_name": "Acme", "meeting_label": "custom"},
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert bad.status_code == 400
