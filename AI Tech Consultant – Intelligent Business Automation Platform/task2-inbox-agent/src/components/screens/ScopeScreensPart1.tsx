"use client";

import React, { useState } from "react";
import {
  CheckCircle2,
  Cpu,
  FileText,
  Layers,
  Play,
  Upload,
} from "lucide-react";
import { TranscriptBundle, TranscriptSummary } from "@/components/types";

export function MeetingUploadScreen({
  transcripts,
  selectedId,
  bundle,
  onSelectTranscript,
  onRefreshList,
}: {
  transcripts: TranscriptSummary[];
  selectedId: number | null;
  bundle: TranscriptBundle | null;
  onSelectTranscript: (id: number) => Promise<void>;
  onRefreshList: () => Promise<void>;
}) {
  const [title, setTitle] = useState("");
  const [clientName, setClientName] = useState("");
  const [rawText, setRawText] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [hourlyRate, setHourlyRate] = useState(150);
  const [currency, setCurrency] = useState("USD");
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState("");

  async function handleUploadOrPaste(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setStatus("");
    try {
      let newId: number | null = null;
      if (file) {
        const fd = new FormData();
        fd.append("title", title || file.name);
        fd.append("client_name", clientName || "Uploaded Client");
        fd.append("meeting_label", "custom");
        fd.append("file", file);
        const res = await fetch("/api/proxy/scope", { method: "POST", body: fd });
        const data = await res.json();
        if (!res.ok) {
          setStatus(data.detail || data.error || "Upload failed.");
          return;
        }
        newId = data.id;
      } else {
        const res = await fetch("/api/proxy/scope", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            path: "/transcripts",
            payload: { title, client_name: clientName || "Client", meeting_label: "custom", raw_text: rawText },
          }),
        });
        const data = await res.json();
        if (!res.ok) {
          setStatus(data.detail || data.error || "Create failed.");
          return;
        }
        newId = data.id;
      }
      setStatus(`Transcript #${newId} saved & chunked.`);
      setTitle("");
      setRawText("");
      setFile(null);
      await onRefreshList();
      if (newId) await onSelectTranscript(newId);
    } finally {
      setBusy(false);
    }
  }

  async function runAgents(tid: number) {
    setBusy(true);
    setStatus("Running 5-Agent Pipeline (Transcript Analyst → Feasibility → Scope → Estimation → Proposal)...");
    try {
      const res = await fetch("/api/proxy/scope", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          path: `/transcripts/${tid}/process`,
          payload: { hourly_rate: hourlyRate, currency },
        }),
      });
      const data = await res.json();
      if (res.ok) {
        setStatus(
          `5-Agent Pipeline complete! Extracted ${data.requirements_count} requirements, ${data.kb_calls} Knowledge Brain calls, estimated ${data.total_likely_hours} likely hrs.`
        );
        await onRefreshList();
        await onSelectTranscript(tid);
      } else {
        setStatus(data.detail || data.error || "Pipeline failed.");
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Meeting Transcript Upload & 5-Agent Orchestrator</h2>
        <p className="text-sm text-slate-500">
          Select one of the labeled Sample/Demo transcripts (Meetings A, B, C) or upload TXT/PDF/DOCX transcripts to trigger the 5-agent pipeline.
        </p>
      </div>

      {status && (
        <div className="rounded-xl border border-indigo-200 bg-indigo-50 px-4 py-3 text-xs font-medium text-indigo-800">{status}</div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Transcript Selector & Pipeline Runner */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-900">Available Meetings ({transcripts.length})</h3>
            <div className="flex items-center gap-2 text-xs">
              <label>Rate:</label>
              <input
                type="number"
                value={hourlyRate}
                onChange={(e) => setHourlyRate(Number(e.target.value))}
                className="w-16 rounded-lg border border-slate-200 px-2 py-1"
              />
              <select value={currency} onChange={(e) => setCurrency(e.target.value)} className="rounded-lg border border-slate-200 px-2 py-1">
                <option value="USD">USD</option>
                <option value="EUR">EUR</option>
                <option value="GBP">GBP</option>
              </select>
            </div>
          </div>

          <div className="space-y-2.5">
            {transcripts.map((t) => (
              <div
                key={t.id}
                onClick={() => void onSelectTranscript(t.id)}
                className={`rounded-xl border p-3.5 cursor-pointer transition ${
                  t.id === selectedId ? "border-indigo-500 bg-indigo-50/40" : "border-slate-100 hover:bg-slate-50"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="font-semibold text-sm text-slate-900">{t.title}</div>
                  {t.has_approved_baseline && (
                    <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-700">
                      APPROVED BASELINE
                    </span>
                  )}
                </div>
                <div className="mt-1 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
                  <span>{t.client_name} • {t.speakers.length} speakers • {t.chunk_count} chunks</span>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      void runAgents(t.id);
                    }}
                    disabled={busy}
                    className="inline-flex items-center gap-1 rounded-lg bg-slate-900 px-3 py-1.5 text-[11px] font-semibold text-white hover:bg-slate-700 cursor-pointer disabled:opacity-50"
                  >
                    <Play className="h-3 w-3" /> Run 5 Agents
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Upload New Transcript */}
        <form onSubmit={handleUploadOrPaste} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
          <h3 className="text-sm font-bold text-slate-900 inline-flex items-center gap-2">
            <Upload className="h-4 w-4 text-indigo-600" /> Upload TXT / PDF / DOCX or Paste Transcript
          </h3>
          <div className="grid grid-cols-2 gap-3">
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Meeting Title"
              className="rounded-xl border border-slate-200 px-3 py-2 text-xs"
              required={!file}
            />
            <input
              type="text"
              value={clientName}
              onChange={(e) => setClientName(e.target.value)}
              placeholder="Client Name"
              className="rounded-xl border border-slate-200 px-3 py-2 text-xs"
            />
          </div>
          <input
            type="file"
            accept=".txt,.md,.pdf,.docx"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            className="w-full rounded-xl border border-dashed border-slate-300 p-3 text-xs text-slate-600"
          />
          <textarea
            rows={5}
            value={rawText}
            onChange={(e) => setRawText(e.target.value)}
            placeholder="[00:00] Consultant: ...&#10;[00:25] Client: We need..."
            className="w-full rounded-xl border border-slate-200 p-3 text-xs font-mono"
            required={!file}
          />
          <button
            type="submit"
            disabled={busy}
            className="rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-500 cursor-pointer disabled:opacity-50"
          >
            Save & Chunk Transcript
          </button>
        </form>
      </div>

      {bundle && (
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="text-sm font-bold text-slate-900 mb-2 inline-flex items-center gap-2">
            <FileText className="h-4 w-4 text-slate-500" /> Preserved Transcript Preview ({bundle.transcript.title})
          </h3>
          <pre className="max-h-60 overflow-y-auto whitespace-pre-wrap rounded-xl bg-slate-50 p-4 text-xs font-mono text-slate-700 border border-slate-100">
            {bundle.transcript.raw_text}
          </pre>
        </div>
      )}
    </div>
  );
}

export function RequirementExtractionScreen({ bundle }: { bundle: TranscriptBundle | null }) {
  if (!bundle) return <EmptyScopeNotice />;
  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Requirement Extraction View — {bundle.transcript.title}</h2>
        <p className="text-sm text-slate-500">Agent 1 (Transcript Analyst) output with speaker, timestamp, and verbatim source passages.</p>
      </div>

      {bundle.requirements.length === 0 ? (
        <div className="rounded-2xl border border-amber-200 bg-amber-50 p-6 text-sm text-amber-800">
          No requirements extracted yet. Click <strong>Run 5 Agents</strong> on the Meeting Transcript Upload screen.
        </div>
      ) : (
        <div className="rounded-2xl border border-slate-200 bg-white overflow-hidden shadow-sm">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-500">
              <tr>
                <th className="px-4 py-3">ID</th>
                <th className="px-4 py-3">Requirement</th>
                <th className="px-4 py-3">Speaker &amp; Timestamp</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Priority</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {bundle.requirements.map((r) => (
                <tr key={r.id} className="align-top hover:bg-slate-50">
                  <td className="px-4 py-3 font-mono font-semibold text-indigo-600">{r.req_code}</td>
                  <td className="px-4 py-3 space-y-1">
                    <p className="font-medium text-slate-900">{r.description}</p>
                    <p className="text-[11px] text-slate-500 italic">Source: {r.source_passage}</p>
                  </td>
                  <td className="px-4 py-3 text-slate-600">{r.speaker} ({r.timestamp_ref})</td>
                  <td className="px-4 py-3">
                    <span className="rounded-full bg-slate-100 px-2.5 py-0.5 font-semibold text-slate-700">{r.status}</span>
                  </td>
                  <td className="px-4 py-3 font-semibold">{r.priority}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export function ProductFeasibilityScreen({ bundle }: { bundle: TranscriptBundle | null }) {
  if (!bundle) return <EmptyScopeNotice />;
  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Product Feasibility View (Knowledge Brain Verified)</h2>
        <p className="text-sm text-slate-500">Agent 2 checks every requirement against Task 1&apos;s Knowledge Brain REST API.</p>
      </div>

      <div className="grid grid-cols-1 gap-4">
        {bundle.requirements.map((r) => (
          <div key={r.id} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Cpu className="h-4 w-4 text-indigo-600" />
                <span className="font-mono text-xs font-bold text-indigo-700">{r.req_code}</span>
                <span className="font-semibold text-sm text-slate-900">{r.description}</span>
              </div>
              <span
                className={`rounded-full px-3 py-1 text-xs font-semibold ${
                  r.feasibility_classification === "existing_configuration"
                    ? "bg-emerald-50 text-emerald-700"
                    : r.feasibility_classification === "potential_custom_development"
                    ? "bg-amber-50 text-amber-800"
                    : r.feasibility_classification === "needs_clarification"
                    ? "bg-rose-50 text-rose-700"
                    : "bg-cyan-50 text-cyan-700"
                }`}
              >
                {r.feasibility_classification}
              </span>
            </div>
            <p className="text-xs text-slate-600">{r.existing_solution}</p>
            {r.feasibility_evidence.length > 0 && (
              <div className="flex flex-wrap gap-2 pt-1">
                {r.feasibility_evidence.map((ev, idx) => (
                  <a
                    key={idx}
                    href={ev.article_url}
                    target="_blank"
                    rel="noreferrer"
                    className="rounded-lg bg-slate-50 border border-slate-200 px-2.5 py-1 text-[11px] text-indigo-600 hover:underline"
                  >
                    KB: {ev.article_title}
                  </a>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

export function ScopeBuilderScreen({ bundle }: { bundle: TranscriptBundle | null }) {
  if (!bundle || !bundle.scope) return <EmptyScopeNotice />;
  const s = bundle.scope;

  const sections: Array<{ title: string; items: string[] }> = [
    { title: "Deliverables", items: s.deliverables },
    { title: "Explicit Exclusions", items: s.exclusions },
    { title: "Assumptions (Labeled)", items: s.assumptions },
    { title: "Dependencies", items: s.dependencies },
    { title: "Acceptance Criteria", items: s.acceptance_criteria },
    { title: "Client Responsibilities", items: s.client_responsibilities },
    { title: "Risks & Contradictions", items: s.risks },
    { title: "Open Questions", items: s.open_questions },
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Scope of Work Builder (v{s.version})</h2>
          <p className="text-sm text-slate-500">Target Deadline: <strong>{s.deadline_target || "TBD"}</strong></p>
        </div>
        {s.is_approved_baseline && (
          <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-3 py-1 text-xs font-bold text-emerald-800">
            <CheckCircle2 className="h-4 w-4" /> Approved Baseline
          </span>
        )}
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
        <div>
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">Project Objective</h3>
          <p className="text-sm text-slate-800 mt-1">{s.project_objective}</p>
        </div>
        <div>
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">Problem Statement</h3>
          <p className="text-sm text-slate-800 mt-1">{s.problem_statement}</p>
        </div>
        <div>
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">Proposed Solution</h3>
          <p className="text-sm text-slate-800 mt-1">{s.proposed_solution}</p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {sections.map((sec) => (
          <div key={sec.title} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="text-sm font-bold text-slate-900 mb-2 inline-flex items-center gap-2">
              <Layers className="h-4 w-4 text-indigo-600" /> {sec.title}
            </h3>
            <ul className="list-disc pl-5 space-y-1 text-xs text-slate-700">
              {sec.items.map((item, idx) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </div>
  );
}

function EmptyScopeNotice() {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
      Select and process a meeting transcript on the <strong>Meeting Transcript Upload</strong> screen first.
    </div>
  );
}
