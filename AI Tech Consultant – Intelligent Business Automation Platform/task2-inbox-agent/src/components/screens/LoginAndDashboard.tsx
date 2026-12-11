"use client";

import React, { useState } from "react";
import {
  Activity,
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  Clock,
  FileText,
  Lock,
  Mail,
  RefreshCw,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { DashboardPayload, ScreenId, UserSession } from "@/components/types";

export function LoginScreen({
  onLogin,
  liveClaudeEnabled,
}: {
  onLogin: (user: UserSession) => void;
  liveClaudeEnabled: boolean;
}) {
  const [email, setEmail] = useState("alex.consultant@businesslabs.ai");
  const [password, setPassword] = useState("capstone2026");
  const [name, setName] = useState("Alex Mercer");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await fetch("/api/auth", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password, name }),
      });
      const data = (await res.json()) as { authenticated?: boolean; user?: UserSession; error?: string };
      if (!res.ok || !data.authenticated || !data.user) {
        setError(data.error || "Sign in failed.");
      } else {
        onLogin(data.user);
      }
    } catch {
      setError("Network error while signing in.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#070c18] via-[#0b1324] to-[#131f38] flex items-center justify-center p-6">
      <div className="w-full max-w-md rounded-2xl border border-slate-700/60 bg-slate-900/90 p-8 shadow-2xl backdrop-blur">
        <div className="flex items-center gap-3 mb-6">
          <div className="h-11 w-11 rounded-xl bg-gradient-to-br from-indigo-500 to-cyan-400 flex items-center justify-center text-white shadow-lg">
            <Sparkles className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-white tracking-tight">AI Tech Consultant</h1>
            <p className="text-xs text-slate-400">Business Labs • Anthropic Applied AI Capstone</p>
          </div>
        </div>

        <div className="mb-5 rounded-xl border border-slate-700 bg-slate-800/60 p-3 text-xs text-slate-300 flex items-center justify-between">
          <span>Active AI Mode:</span>
          <span
            className={`px-2 py-0.5 rounded-full font-medium ${
              liveClaudeEnabled
                ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40"
                : "bg-amber-500/20 text-amber-300 border border-amber-500/40"
            }`}
          >
            {liveClaudeEnabled ? "Live Claude API" : "Explicit Demo Mode"}
          </span>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">Full Name</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-slate-950/70 px-3.5 py-2.5 text-sm text-white focus:border-indigo-400 focus:outline-none"
              required
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">Work Email</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-slate-950/70 px-3.5 py-2.5 text-sm text-white focus:border-indigo-400 focus:outline-none"
              required
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-slate-950/70 px-3.5 py-2.5 text-sm text-white focus:border-indigo-400 focus:outline-none"
              required
            />
          </div>

          {error && (
            <div className="rounded-xl bg-rose-500/15 border border-rose-500/40 px-3 py-2 text-xs text-rose-200">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-xl bg-gradient-to-r from-indigo-500 to-cyan-500 py-2.5 text-sm font-semibold text-white shadow-lg hover:from-indigo-400 hover:to-cyan-400 transition disabled:opacity-50 flex items-center justify-center gap-2 cursor-pointer"
          >
            <Lock className="h-4 w-4" />
            {loading ? "Authenticating..." : "Sign In to Platform"}
          </button>
        </form>
      </div>
    </div>
  );
}

export function MainDashboardScreen({
  data,
  loading,
  onRefresh,
  onNavigate,
}: {
  data: DashboardPayload | null;
  loading: boolean;
  onRefresh: () => void;
  onNavigate: (s: ScreenId) => void;
}) {
  const m = data?.metrics;

  const cards = [
    { label: "Knowledge Articles Indexed", value: m?.articles_indexed ?? 0, icon: BookOpen, color: "text-indigo-600 bg-indigo-50", nav: "kb-ingest" as ScreenId },
    { label: "Articles Updated (Latest Run)", value: m?.articles_updated ?? 0, icon: RefreshCw, color: "text-cyan-600 bg-cyan-50", nav: "kb-ingest" as ScreenId },
    { label: "Knowledge Queries", value: m?.knowledge_queries ?? 0, icon: Activity, color: "text-blue-600 bg-blue-50", nav: "kb-chat" as ScreenId },
    { label: "Unanswered Questions", value: m?.unanswered_questions ?? 0, icon: AlertTriangle, color: "text-amber-600 bg-amber-50", nav: "kb-escalations" as ScreenId },
    { label: "Active Escalations", value: m?.active_escalations ?? 0, icon: ShieldCheck, color: "text-rose-600 bg-rose-50", nav: "kb-escalations" as ScreenId },
    { label: "Emails Processed", value: `${m?.emails_processed ?? 0} / ${m?.emails_total ?? 50}`, icon: Mail, color: "text-emerald-600 bg-emerald-50", nav: "inbox" as ScreenId },
    { label: "Draft Approval Rate", value: `${m?.draft_approval_rate ?? 0}%`, icon: CheckCircle2, color: "text-teal-600 bg-teal-50", nav: "feedback" as ScreenId },
    { label: "Human Edit Rate", value: `${m?.human_edit_rate ?? 0}%`, icon: FileText, color: "text-violet-600 bg-violet-50", nav: "feedback" as ScreenId },
    { label: "Meetings Processed", value: m?.meetings_processed ?? 0, icon: FileText, color: "text-sky-600 bg-sky-50", nav: "meeting-upload" as ScreenId },
    { label: "Total Estimated Dev Hours", value: `${m?.total_estimated_hours ?? 0} hrs`, icon: Clock, color: "text-indigo-600 bg-indigo-50", nav: "estimation" as ScreenId },
    { label: "Pending Proposals", value: m?.pending_proposals ?? 0, icon: AlertTriangle, color: "text-orange-600 bg-orange-50", nav: "approvals" as ScreenId },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Executive Operations Overview</h2>
          <p className="text-sm text-slate-500">
            Real-time telemetry across Knowledge Brain (Task 1), Inbox Agent (Task 2), and Meeting-to-Scope (Task 3).
          </p>
        </div>
        <button
          onClick={onRefresh}
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2 text-sm font-medium text-slate-700 shadow-sm hover:bg-slate-50 cursor-pointer"
        >
          <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          Refresh Metrics
        </button>
      </div>

      {/* Service Health Strip */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">Task 1 • Knowledge Brain</p>
            <p className="text-sm font-semibold text-slate-800 mt-0.5">{data?.services.task1.url || "http://localhost:8001"}</p>
          </div>
          <span
            className={`px-3 py-1 rounded-full text-xs font-semibold ${
              data?.services.task1.online
                ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
                : "bg-rose-50 text-rose-700 border border-rose-200"
            }`}
          >
            {data?.services.task1.online ? "Online" : "Offline"}
          </span>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">Task 2 • Inbox Agent & UI</p>
            <p className="text-sm font-semibold text-slate-800 mt-0.5">{data?.services.task2.model}</p>
          </div>
          <span className="px-3 py-1 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
            Online
          </span>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">Task 3 • Meeting to Scope</p>
            <p className="text-sm font-semibold text-slate-800 mt-0.5">{data?.services.task3.url || "http://localhost:8003"}</p>
          </div>
          <span
            className={`px-3 py-1 rounded-full text-xs font-semibold ${
              data?.services.task3.online
                ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
                : "bg-rose-50 text-rose-700 border border-rose-200"
            }`}
          >
            {data?.services.task3.online ? "Online" : "Offline"}
          </span>
        </div>
      </div>

      {/* 11 Required KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {cards.map((c) => {
          const Icon = c.icon;
          return (
            <button
              key={c.label}
              onClick={() => onNavigate(c.nav)}
              className="text-left rounded-2xl border border-slate-200 bg-white p-5 shadow-sm hover:shadow-md hover:border-indigo-200 transition cursor-pointer"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-500">{c.label}</span>
                <span className={`p-2 rounded-xl ${c.color}`}>
                  <Icon className="h-4 w-4" />
                </span>
              </div>
              <p className="mt-3 text-2xl font-bold text-slate-900">{c.value}</p>
            </button>
          );
        })}
      </div>

      {/* Quick Workflow Launchers */}
      <div className="rounded-2xl border border-slate-200 bg-gradient-to-r from-[#0b1324] to-[#1a2947] p-6 text-white shadow-lg">
        <h3 className="text-lg font-semibold">End-to-End Platform Workflows</h3>
        <p className="text-xs text-slate-300 mt-1">
          Tasks 2 and 3 integrate directly with Task 1&apos;s REST API (`/query`) for grounded documentation retrieval.
        </p>
        <div className="mt-4 flex flex-wrap gap-3">
          <button
            onClick={() => onNavigate("kb-chat")}
            className="rounded-xl bg-white/10 hover:bg-white/20 px-4 py-2 text-xs font-semibold transition cursor-pointer"
          >
            Ask Knowledge Brain →
          </button>
          <button
            onClick={() => onNavigate("inbox")}
            className="rounded-xl bg-indigo-500 hover:bg-indigo-400 px-4 py-2 text-xs font-semibold transition cursor-pointer"
          >
            Triage 50 Customer Emails →
          </button>
          <button
            onClick={() => onNavigate("meeting-upload")}
            className="rounded-xl bg-cyan-500 hover:bg-cyan-400 px-4 py-2 text-xs font-semibold transition cursor-pointer"
          >
            Run 5-Agent Meeting-to-Scope →
          </button>
        </div>
      </div>
    </div>
  );
}
