"use client";

import React, { useEffect, useState } from "react";
import { BarChart3, CheckCircle2, Settings, Sliders } from "lucide-react";
import { DashboardPayload, EvalTaskReport } from "@/components/types";

export function EvaluationDashboardScreen({ data }: { data: DashboardPayload | null }) {
  const tasks: Array<{ title: string; report: EvalTaskReport | undefined }> = [
    { title: "Task 1 — Knowledge Brain (24 Cases)", report: data?.evals.task1 },
    { title: "Task 2 — Inbox Agent (24 Cases)", report: data?.evals.task2 },
    { title: "Task 3 — Meeting to Scope (24 Cases)", report: data?.evals.task3 },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Evaluation & Claude Model Comparison Dashboard</h2>
        <p className="text-sm text-slate-500">
          Executed evaluation suites across all 3 tasks comparing Claude Sonnet 4 vs Claude 3.5 Haiku. Unexecuted suites display PENDING.
        </p>
      </div>

      <div className="space-y-5">
        {tasks.map(({ title, report }) => (
          <div key={title} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-base font-bold text-slate-900 inline-flex items-center gap-2">
                <BarChart3 className="h-4 w-4 text-indigo-600" /> {title}
              </h3>
              <span className="text-xs text-slate-400">
                {report?.executed_at ? `Executed: ${report.executed_at.slice(0, 19)}` : "STATUS: PENDING"}
              </span>
            </div>

            {!report || !report.models || report.models.length === 0 ? (
              <div className="rounded-xl bg-amber-50 border border-amber-200 p-4 text-xs text-amber-800">
                PENDING — Run evaluation script to populate verified metrics.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 text-slate-500">
                    <tr>
                      <th className="px-4 py-2.5">Model Configuration</th>
                      <th className="px-4 py-2.5">Mode</th>
                      <th className="px-4 py-2.5">Passed</th>
                      <th className="px-4 py-2.5">Accuracy</th>
                      <th className="px-4 py-2.5">Quality Score</th>
                      <th className="px-4 py-2.5">Avg Latency</th>
                      <th className="px-4 py-2.5">Tokens</th>
                      <th className="px-4 py-2.5">Est. Cost</th>
                      <th className="px-4 py-2.5">Failure Rate</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {report.models.map((m) => (
                      <tr key={m.model_requested}>
                        <td className="px-4 py-3 font-mono font-semibold text-slate-900">{m.model_requested}</td>
                        <td className="px-4 py-3">
                          <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${m.is_demo ? "bg-amber-100 text-amber-800" : "bg-emerald-100 text-emerald-800"}`}>
                            {m.is_demo ? "Demo Fallback" : "Live Claude"}
                          </span>
                        </td>
                        <td className="px-4 py-3 font-mono">{m.passed} / {m.total_cases}</td>
                        <td className="px-4 py-3 font-semibold text-emerald-700">{(m.accuracy * 100).toFixed(1)}%</td>
                        <td className="px-4 py-3 font-mono">{m.quality_score}</td>
                        <td className="px-4 py-3 font-mono">{m.avg_latency_ms} ms</td>
                        <td className="px-4 py-3 font-mono">{m.total_tokens}</td>
                        <td className="px-4 py-3 font-mono">${m.estimated_cost_usd}</td>
                        <td className="px-4 py-3 font-mono">{(m.failure_rate * 100).toFixed(1)}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

export function SettingsConfigScreen() {
  const [cfg, setCfg] = useState<Record<string, unknown> | null>(null);
  const [kbPrompts, setKbPrompts] = useState<Record<string, unknown>>({});
  const [primaryModel, setPrimaryModel] = useState("claude-sonnet-4-20250514");
  const [fastModel, setFastModel] = useState("claude-3-5-haiku-20241022");
  const [llmMode, setLlmMode] = useState("auto");
  const [rate, setRate] = useState(150);
  const [currency, setCurrency] = useState("USD");
  const [msg, setMsg] = useState("");

  async function load() {
    const [sRes, pRes] = await Promise.all([fetch("/api/settings"), fetch("/api/proxy/kb?path=/prompts")]);
    if (sRes.ok) {
      const s = await sRes.json();
      setCfg(s);
      setPrimaryModel(s.primaryModel);
      setFastModel(s.fastModel);
      setLlmMode(s.llmMode);
      setRate(s.defaultHourlyRate);
      setCurrency(s.defaultCurrency);
    }
    if (pRes.ok) setKbPrompts(await pRes.json());
  }

  useEffect(() => {
    void load();
  }, []);

  async function save(e: React.FormEvent) {
    e.preventDefault();
    const res = await fetch("/api/settings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        primaryModel,
        fastModel,
        llmMode,
        defaultHourlyRate: rate,
        defaultCurrency: currency,
      }),
    });
    if (res.ok) {
      setMsg("Runtime model & commercial configuration updated.");
      await load();
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Settings, Models & Prompt Registry</h2>
        <p className="text-sm text-slate-500">
          Configure Claude model selection, explicit Demo/Live mode, estimation rates, and view prompt versions. API keys remain server-side only.
        </p>
      </div>

      {msg && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-semibold text-emerald-800 inline-flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4" /> {msg}
        </div>
      )}

      <form onSubmit={save} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <span className="font-bold text-sm text-slate-900 inline-flex items-center gap-2">
            <Settings className="h-4 w-4 text-indigo-600" /> Model Adapter Configuration
          </span>
          <span className="text-xs text-slate-500">
            ANTHROPIC_API_KEY: <strong>{cfg?.apiKeyConfigured ? "Configured (Server-side)" : "Not Set (Demo Mode Active)"}</strong>
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          <div>
            <label className="block font-semibold text-slate-600 mb-1">Primary Claude Model</label>
            <select value={primaryModel} onChange={(e) => setPrimaryModel(e.target.value)} className="w-full rounded-xl border border-slate-200 px-3 py-2">
              <option value="claude-sonnet-4-20250514">claude-sonnet-4-20250514</option>
              <option value="claude-3-7-sonnet-20250219">claude-3-7-sonnet-20250219</option>
              <option value="claude-3-5-haiku-20241022">claude-3-5-haiku-20241022</option>
            </select>
          </div>
          <div>
            <label className="block font-semibold text-slate-600 mb-1">Fast / Comparison Model</label>
            <select value={fastModel} onChange={(e) => setFastModel(e.target.value)} className="w-full rounded-xl border border-slate-200 px-3 py-2">
              <option value="claude-3-5-haiku-20241022">claude-3-5-haiku-20241022</option>
              <option value="claude-sonnet-4-20250514">claude-sonnet-4-20250514</option>
            </select>
          </div>
          <div>
            <label className="block font-semibold text-slate-600 mb-1">Execution Mode</label>
            <select value={llmMode} onChange={(e) => setLlmMode(e.target.value)} className="w-full rounded-xl border border-slate-200 px-3 py-2">
              <option value="auto">Auto (Live Claude if key present, else Demo)</option>
              <option value="demo">Explicit Demo Mode</option>
              <option value="live">Strict Live Claude Only</option>
            </select>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="block font-semibold text-slate-600 mb-1">Hourly Rate</label>
              <input type="number" value={rate} onChange={(e) => setRate(Number(e.target.value))} className="w-full rounded-xl border border-slate-200 px-3 py-2" />
            </div>
            <div>
              <label className="block font-semibold text-slate-600 mb-1">Currency</label>
              <select value={currency} onChange={(e) => setCurrency(e.target.value)} className="w-full rounded-xl border border-slate-200 px-3 py-2">
                <option value="USD">USD</option>
                <option value="EUR">EUR</option>
                <option value="GBP">GBP</option>
              </select>
            </div>
          </div>
        </div>

        <button type="submit" className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2 text-xs font-semibold text-white hover:bg-indigo-500 cursor-pointer">
          <Sliders className="h-3.5 w-3.5" /> Save Runtime Settings
        </button>
      </form>

      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-3">
        <h3 className="text-sm font-bold text-slate-900">Shared Agent Prompt Registry</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
          {Object.entries(kbPrompts).map(([key, val]) => {
            const entry = val as { current_version: string; versions: Array<{ version: string; model: string; notes: string }> };
            return (
              <div key={key} className="rounded-xl border border-slate-100 bg-slate-50 p-3">
                <div className="flex justify-between font-mono font-semibold text-slate-800">
                  <span>{key}</span>
                  <span className="text-indigo-600">{entry.current_version}</span>
                </div>
                <p className="text-slate-500 mt-1">{entry.versions[entry.versions.length - 1]?.notes}</p>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
