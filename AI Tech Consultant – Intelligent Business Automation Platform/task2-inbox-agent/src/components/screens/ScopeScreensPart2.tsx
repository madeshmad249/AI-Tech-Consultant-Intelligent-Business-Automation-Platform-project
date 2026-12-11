"use client";

import React, { useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  GitCompare,
  Send,
  ShieldCheck,
} from "lucide-react";
import { TranscriptBundle, TranscriptSummary } from "@/components/types";

export function EstimationViewScreen({ bundle }: { bundle: TranscriptBundle | null }) {
  if (!bundle || !bundle.estimate) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
        Process a transcript to generate engineering task estimates.
      </div>
    );
  }
  const est = bundle.estimate;

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Development Estimation View</h2>
        <p className="text-sm text-slate-500">
          Three-point engineering estimates ({est.currency} {est.hourly_rate}/hr). Non-binding until human SOW approval.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="rounded-2xl border border-slate-200 bg-white p-4">
          <p className="text-xs text-slate-500">Low Effort</p>
          <p className="text-2xl font-bold text-slate-900">{est.total_low_hours} hrs</p>
          <p className="text-xs text-slate-500 mt-1">{est.currency} {(est.total_low_hours * est.hourly_rate).toLocaleString()}</p>
        </div>
        <div className="rounded-2xl border border-indigo-200 bg-indigo-50/40 p-4">
          <p className="text-xs text-indigo-600 font-semibold">Likely Effort</p>
          <p className="text-2xl font-bold text-indigo-900">{est.total_likely_hours} hrs</p>
          <p className="text-xs text-indigo-700 mt-1">{est.currency} {(est.total_likely_hours * est.hourly_rate).toLocaleString()}</p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-4">
          <p className="text-xs text-slate-500">High Effort</p>
          <p className="text-2xl font-bold text-slate-900">{est.total_high_hours} hrs</p>
          <p className="text-xs text-slate-500 mt-1">{est.currency} {(est.total_high_hours * est.hourly_rate).toLocaleString()}</p>
        </div>
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white overflow-hidden shadow-sm">
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-50 text-slate-500">
            <tr>
              <th className="px-4 py-3">Task</th>
              <th className="px-4 py-3">Low</th>
              <th className="px-4 py-3">Likely</th>
              <th className="px-4 py-3">High</th>
              <th className="px-4 py-3">Reasoning &amp; Dependencies</th>
              <th className="px-4 py-3">Confidence</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {est.tasks.map((t) => (
              <tr key={t.task_id}>
                <td className="px-4 py-3 font-medium text-slate-900">{t.task}</td>
                <td className="px-4 py-3 font-mono">{t.low_hours}h</td>
                <td className="px-4 py-3 font-mono font-bold text-indigo-700">{t.likely_hours}h</td>
                <td className="px-4 py-3 font-mono">{t.high_hours}h</td>
                <td className="px-4 py-3 text-slate-600">{t.reasoning}</td>
                <td className="px-4 py-3">
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 font-semibold">{t.confidence}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function ProposalGeneratorScreen({
  bundle,
  onReload,
}: {
  bundle: TranscriptBundle | null;
  onReload: () => Promise<void>;
}) {
  const [recipient, setRecipient] = useState("client-stakeholder@example.com");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  if (!bundle || bundle.proposals.length === 0) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
        Process a transcript to generate a client proposal.
      </div>
    );
  }
  const prop = bundle.proposals[0]!;

  async function trySend() {
    setMsg("");
    setErr("");
    const res = await fetch("/api/proxy/scope", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        path: `/proposals/${prop.id}/send`,
        payload: { recipient_email: recipient },
      }),
    });
    const data = await res.json();
    if (!res.ok) setErr(data.detail || "Sending blocked.");
    else {
      setMsg(data.message);
      await onReload();
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Client Proposal Generator (v{prop.version})</h2>
          <p className="text-xs text-slate-500">
            Status: <strong>{prop.approval_status}</strong> • Model: {prop.model_used}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <input
            type="email"
            value={recipient}
            onChange={(e) => setRecipient(e.target.value)}
            className="rounded-xl border border-slate-200 px-3 py-2 text-xs"
          />
          <button
            onClick={() => void trySend()}
            className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-700 cursor-pointer"
          >
            <Send className="h-3.5 w-3.5" /> Send Proposal (Simulated)
          </button>
        </div>
      </div>

      {err && <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-semibold text-rose-700">{err}</div>}
      {msg && <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-semibold text-emerald-700">{msg}</div>}

      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
        <div>
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">Executive Summary</h3>
          <p className="text-sm text-slate-800 mt-1">{prop.executive_summary}</p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="rounded-xl bg-slate-50 p-4 border border-slate-100">
            <h4 className="text-xs font-bold text-slate-700 mb-2">Milestones</h4>
            <ul className="space-y-1.5 text-xs text-slate-700">
              {prop.milestones.map((m, i) => (
                <li key={i}><strong>{m.milestone}</strong> ({m.effort_pct}%) — {m.deliverable}</li>
              ))}
            </ul>
          </div>
          <div className="rounded-xl bg-slate-50 p-4 border border-slate-100">
            <h4 className="text-xs font-bold text-slate-700 mb-2">Pricing Assumptions &amp; Next Steps</h4>
            <ul className="list-disc pl-4 space-y-1 text-xs text-slate-700">
              {prop.pricing_assumptions.map((p, i) => <li key={i}>{p}</li>)}
              {prop.next_steps.map((n, i) => <li key={`n-${i}`}>{n}</li>)}
            </ul>
          </div>
        </div>
        <div>
          <h4 className="text-xs font-bold text-slate-700 mb-1">Agent 5 Consistency Checks</h4>
          <ul className="list-disc pl-5 text-xs text-slate-600">
            {prop.consistency_checks.map((c, i) => <li key={i}>{c}</li>)}
          </ul>
        </div>
      </div>
    </div>
  );
}

export function ScopeComparisonScreen({ transcripts }: { transcripts: TranscriptSummary[] }) {
  const ma = transcripts.find((t) => t.meeting_label === "meeting_a");
  const mc = transcripts.find((t) => t.meeting_label === "meeting_c");
  const [baseId, setBaseId] = useState<number>(ma?.id || transcripts[0]?.id || 1);
  const [follId, setFollId] = useState<number>(mc?.id || transcripts[2]?.id || 3);
  const [diff, setDiff] = useState<Record<string, unknown> | null>(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  async function runCompare() {
    setBusy(true);
    setErr("");
    try {
      const res = await fetch("/api/proxy/scope", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          path: "/scope/compare",
          payload: { baseline_transcript_id: baseId, followup_transcript_id: follId },
        }),
      });
      const data = await res.json();
      if (!res.ok) setErr(data.detail || data.error || "Comparison failed");
      else setDiff(data);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Follow-Up Scope Change Comparison</h2>
        <p className="text-sm text-slate-500">
          Compare a follow-up meeting (e.g. Meeting C) against an <strong>approved baseline</strong> (e.g. Meeting A).
        </p>
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm flex flex-wrap items-center gap-3">
        <select value={baseId} onChange={(e) => setBaseId(Number(e.target.value))} className="rounded-xl border border-slate-200 px-3 py-2 text-xs">
          {transcripts.map((t) => <option key={t.id} value={t.id}>Baseline: {t.title}</option>)}
        </select>
        <GitCompare className="h-4 w-4 text-slate-400" />
        <select value={follId} onChange={(e) => setFollId(Number(e.target.value))} className="rounded-xl border border-slate-200 px-3 py-2 text-xs">
          {transcripts.map((t) => <option key={t.id} value={t.id}>Follow-up: {t.title}</option>)}
        </select>
        <button
          onClick={() => void runCompare()}
          disabled={busy}
          className="rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-500 cursor-pointer"
        >
          {busy ? "Comparing..." : "Compare Against Approved Baseline"}
        </button>
      </div>

      {err && <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-800">{err}</div>}

      {diff && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="rounded-2xl border border-emerald-200 bg-emerald-50/40 p-4 space-y-2">
            <h3 className="text-sm font-bold text-emerald-900">Added Requirements ({(diff.added_requirements as unknown[]).length})</h3>
            {(diff.added_requirements as Array<{ req_code: string; description: string }>).map((r, i) => (
              <div key={i} className="rounded-lg bg-white p-2.5 text-xs border border-emerald-100">
                <strong>{r.req_code}:</strong> {r.description}
              </div>
            ))}
          </div>
          <div className="rounded-2xl border border-rose-200 bg-rose-50/40 p-4 space-y-2">
            <h3 className="text-sm font-bold text-rose-900">Removed &amp; Out-of-Scope</h3>
            {(diff.removed_requirements as Array<{ followup?: { description: string } }>).map((r, i) => (
              <div key={`rem-${i}`} className="rounded-lg bg-white p-2.5 text-xs border border-rose-100">
                <strong>Removed:</strong> {r.followup?.description}
              </div>
            ))}
            {(diff.out_of_scope_requests as Array<{ description: string }>).map((r, i) => (
              <div key={`oos-${i}`} className="rounded-lg bg-white p-2.5 text-xs border border-amber-200">
                <strong>Out of Scope:</strong> {r.description}
              </div>
            ))}
          </div>
          <div className="rounded-2xl border border-amber-200 bg-amber-50/40 p-4 space-y-2">
            <h3 className="text-sm font-bold text-amber-900">Modified Requirements ({(diff.modified_requirements as unknown[]).length})</h3>
            {(diff.modified_requirements as Array<{ baseline?: { description: string }; followup?: { description: string } }>).map((r, i) => (
              <div key={i} className="rounded-lg bg-white p-2.5 text-xs border border-amber-100 space-y-1">
                {r.baseline && <p className="text-slate-400 line-through">Before: {r.baseline.description}</p>}
                {r.followup && <p className="text-slate-900 font-medium">After: {r.followup.description}</p>}
              </div>
            ))}
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-4 space-y-2 text-xs">
            <h3 className="text-sm font-bold text-slate-900">Deadline &amp; Estimate Delta</h3>
            <p>
              Deadline: <strong>{(diff.deadline_change as { baseline_deadline: string }).baseline_deadline}</strong> →{" "}
              <strong>{(diff.deadline_change as { followup_deadline: string }).followup_deadline}</strong>
            </p>
            <p>
              Likely Hours: <strong>{(diff.estimate_change as { baseline_likely_hours: number }).baseline_likely_hours}h</strong> →{" "}
              <strong>{(diff.estimate_change as { followup_likely_hours: number }).followup_likely_hours}h</strong>{" "}
              (Delta: <strong>{(diff.estimate_change as { hours_delta: number }).hours_delta}h</strong>)
            </p>
          </div>
        </div>
      )}
    </div>
  );
}

export function ApprovalManagementScreen({
  bundle,
  onReload,
}: {
  bundle: TranscriptBundle | null;
  onReload: () => Promise<void>;
}) {
  const [reviewer, setReviewer] = useState("Principal Tech Consultant");
  const [notes, setNotes] = useState("");
  const [msg, setMsg] = useState("");

  if (!bundle || bundle.proposals.length === 0) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
        No proposals generated for the selected meeting yet.
      </div>
    );
  }
  const prop = bundle.proposals[0]!;

  async function decide(decision: "approved" | "changes_requested") {
    setMsg("");
    const res = await fetch("/api/proxy/scope", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        path: `/proposals/${prop.id}/approve`,
        payload: {
          reviewer_name: reviewer,
          decision,
          notes,
          mark_as_approved_baseline: decision === "approved",
        },
      }),
    });
    const data = await res.json();
    if (res.ok) {
      setMsg(`Proposal #${prop.id} marked '${data.approval_status}' by ${data.reviewer_name}.`);
      await onReload();
    } else {
      setMsg(data.detail || "Approval failed");
    }
  }

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Proposal Approval & Baseline Management</h2>
        <p className="text-sm text-slate-500">
          Human sign-off is strictly enforced before any proposal can be sent or used as a comparison baseline.
        </p>
      </div>

      {msg && <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-medium text-emerald-800">{msg}</div>}

      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-indigo-600" />
            <span className="font-bold text-slate-900">Proposal #{prop.id} (v{prop.version})</span>
          </div>
          <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-700">
            Status: {prop.approval_status}
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          <div className="rounded-xl bg-slate-50 p-4">
            <p className="font-semibold text-slate-700 mb-1">Open Questions Requiring Sign-off</p>
            <ul className="list-disc pl-4 space-y-1 text-slate-600">
              {(bundle.scope?.open_questions ?? []).map((q, i) => <li key={i}>{q}</li>)}
            </ul>
          </div>
          <div className="rounded-xl bg-slate-50 p-4">
            <p className="font-semibold text-slate-700 mb-1">Estimate Summary</p>
            <p className="text-slate-600">
              Total Likely Effort: <strong>{bundle.estimate?.total_likely_hours ?? 0} hours</strong> ({bundle.estimate?.currency} {bundle.estimate?.hourly_rate}/hr)
            </p>
            {prop.reviewer_name && (
              <p className="mt-2 text-emerald-700">
                Last reviewed by {prop.reviewer_name} at {prop.reviewed_at}
              </p>
            )}
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <input
            type="text"
            value={reviewer}
            onChange={(e) => setReviewer(e.target.value)}
            placeholder="Reviewer Name"
            className="rounded-xl border border-slate-200 px-3 py-2 text-xs"
          />
          <input
            type="text"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Approval notes or requested changes..."
            className="rounded-xl border border-slate-200 px-3 py-2 text-xs"
          />
        </div>

        <div className="flex flex-wrap gap-3">
          <button
            onClick={() => void decide("approved")}
            className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-500 cursor-pointer"
          >
            <CheckCircle2 className="h-4 w-4" /> Approve &amp; Lock as Baseline
          </button>
          <button
            onClick={() => void decide("changes_requested")}
            className="inline-flex items-center gap-1.5 rounded-xl bg-amber-50 border border-amber-200 px-4 py-2 text-xs font-semibold text-amber-800 hover:bg-amber-100 cursor-pointer"
          >
            <AlertTriangle className="h-4 w-4" /> Request Changes
          </button>
        </div>
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="text-sm font-bold text-slate-900 mb-2 inline-flex items-center gap-2">
          <Clock className="h-4 w-4 text-slate-400" /> Audit History ({bundle.audits.length})
        </h3>
        <div className="space-y-1.5 text-xs">
          {bundle.audits.map((a) => (
            <div key={a.id} className="flex justify-between rounded-lg bg-slate-50 px-3 py-2">
              <span><strong>{a.action}</strong> by {a.actor} ({a.entity_type} #{a.entity_id})</span>
              <span className="font-mono text-slate-400">{a.created_at.slice(0, 19)}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
