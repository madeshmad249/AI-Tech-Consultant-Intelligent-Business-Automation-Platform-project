"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  BookOpen,
  CheckSquare,
  Cpu,
  Database,
  FileSpreadsheet,
  FileText,
  GitCompare,
  Inbox,
  Layers,
  LayoutDashboard,
  LogOut,
  Mail,
  MessageSquare,
  Settings,
  ShieldAlert,
  Sparkles,
  Upload,
} from "lucide-react";
import {
  DashboardPayload,
  EmailRecord,
  ScreenId,
  TranscriptBundle,
  TranscriptSummary,
  UserSession,
} from "@/components/types";
import { LoginScreen, MainDashboardScreen } from "@/components/screens/LoginAndDashboard";
import {
  EscalationManagementScreen,
  IngestionMonitorScreen,
  KnowledgeChatScreen,
} from "@/components/screens/KnowledgeScreens";
import {
  EmailDetailEditorScreen,
  FeedbackLearningScreen,
  InboxManagementScreen,
} from "@/components/screens/InboxScreens";
import {
  MeetingUploadScreen,
  ProductFeasibilityScreen,
  RequirementExtractionScreen,
  ScopeBuilderScreen,
} from "@/components/screens/ScopeScreensPart1";
import {
  ApprovalManagementScreen,
  EstimationViewScreen,
  ProposalGeneratorScreen,
  ScopeComparisonScreen,
} from "@/components/screens/ScopeScreensPart2";
import { EvaluationDashboardScreen, SettingsConfigScreen } from "@/components/screens/AdminScreens";

const NAV_GROUPS: Array<{
  title: string;
  items: Array<{ id: ScreenId; label: string; icon: React.ComponentType<{ className?: string }> }>;
}> = [
  {
    title: "Overview",
    items: [{ id: "dashboard", label: "Main Dashboard", icon: LayoutDashboard }],
  },
  {
    title: "Task 1 • Knowledge Brain",
    items: [
      { id: "kb-chat", label: "Knowledge Chat", icon: MessageSquare },
      { id: "kb-ingest", label: "Ingestion Monitor", icon: Database },
      { id: "kb-escalations", label: "Human Escalations", icon: ShieldAlert },
    ],
  },
  {
    title: "Task 2 • Inbox Agent",
    items: [
      { id: "inbox", label: "Inbox Management", icon: Inbox },
      { id: "email-detail", label: "Email & Draft Editor", icon: Mail },
      { id: "feedback", label: "Feedback & Learning", icon: Activity },
    ],
  },
  {
    title: "Task 3 • Meeting to Scope",
    items: [
      { id: "meeting-upload", label: "Transcript Upload", icon: Upload },
      { id: "requirements", label: "Requirement Extraction", icon: FileText },
      { id: "feasibility", label: "Product Feasibility", icon: Cpu },
      { id: "scope", label: "Scope of Work Builder", icon: Layers },
      { id: "estimation", label: "Dev Estimation", icon: FileSpreadsheet },
      { id: "proposal", label: "Proposal Generator", icon: BookOpen },
      { id: "scope-diff", label: "Scope Comparison", icon: GitCompare },
      { id: "approvals", label: "Approval Management", icon: CheckSquare },
    ],
  },
  {
    title: "Governance & Evals",
    items: [
      { id: "evals", label: "Evaluation Dashboard", icon: BarChart3 },
      { id: "settings", label: "Settings & Models", icon: Settings },
    ],
  },
];

export default function PlatformPage() {
  const [session, setSession] = useState<UserSession | null>(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [screen, setScreen] = useState<ScreenId>("dashboard");

  const [dashboard, setDashboard] = useState<DashboardPayload | null>(null);
  const [dashLoading, setDashLoading] = useState(false);
  const [emails, setEmails] = useState<EmailRecord[]>([]);
  const [selectedEmail, setSelectedEmail] = useState<EmailRecord | null>(null);

  const [transcripts, setTranscripts] = useState<TranscriptSummary[]>([]);
  const [selectedTranscriptId, setSelectedTranscriptId] = useState<number | null>(null);
  const [bundle, setBundle] = useState<TranscriptBundle | null>(null);

  const loadDashboard = useCallback(async () => {
    setDashLoading(true);
    try {
      const res = await fetch("/api/dashboard");
      if (res.ok) setDashboard(await res.json());
    } finally {
      setDashLoading(false);
    }
  }, []);

  const loadEmails = useCallback(async (focusId?: number) => {
    const res = await fetch("/api/emails");
    if (res.ok) {
      const data = (await res.json()) as { emails: EmailRecord[] };
      setEmails(data.emails);
      if (focusId) {
        const match = data.emails.find((e) => e.id === focusId);
        if (match) setSelectedEmail(match);
      } else if (data.emails.length > 0) {
        setSelectedEmail((prev) => prev ?? data.emails[0]!);
      }
    }
  }, []);

  const selectTranscript = useCallback(async (id: number) => {
    setSelectedTranscriptId(id);
    const res = await fetch(`/api/proxy/scope?path=/transcripts/${id}`);
    if (res.ok) setBundle(await res.json());
  }, []);

  const loadTranscripts = useCallback(async () => {
    const res = await fetch("/api/proxy/scope?path=/transcripts");
    if (res.ok) {
      const list = (await res.json()) as TranscriptSummary[];
      setTranscripts(list);
      if (list.length > 0 && !selectedTranscriptId) {
        await selectTranscript(list[0]!.id);
      }
    }
  }, [selectedTranscriptId, selectTranscript]);

  useEffect(() => {
    async function init() {
      try {
        const aRes = await fetch("/api/auth");
        if (aRes.ok) {
          const a = (await aRes.json()) as { authenticated: boolean; user: UserSession | null };
          if (a.authenticated && a.user) setSession(a.user);
        }
      } finally {
        setAuthChecked(true);
      }
      await Promise.all([loadDashboard(), loadEmails(), loadTranscripts()]);
    }
    void init();
  }, [loadDashboard, loadEmails, loadTranscripts]);

  async function logout() {
    await fetch("/api/auth", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "logout" }),
    });
    setSession(null);
  }

  if (!authChecked) {
    return (
      <div className="min-h-screen bg-[#070c18] text-slate-300 flex items-center justify-center text-sm">
        Initializing AI Tech Consultant Platform...
      </div>
    );
  }

  if (!session) {
    return (
      <LoginScreen
        onLogin={(user) => {
          setSession(user);
          setScreen("dashboard");
        }}
        liveClaudeEnabled={Boolean(dashboard?.liveClaudeEnabled)}
      />
    );
  }

  return (
    <div className="min-h-screen flex bg-[#f8fafc] text-slate-900">
      {/* Dark Navy Sidebar */}
      <aside className="w-64 shrink-0 bg-[#0b1324] text-slate-200 flex flex-col border-r border-slate-800">
        <div className="p-5 border-b border-slate-800 flex items-center gap-3">
          <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-indigo-500 to-cyan-400 flex items-center justify-center text-white shadow">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <div className="font-bold text-sm text-white leading-tight">AI Tech Consultant</div>
            <div className="text-[11px] text-slate-400">Anthropic Capstone</div>
          </div>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-5">
          {NAV_GROUPS.map((group) => (
            <div key={group.title}>
              <p className="px-3 mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                {group.title}
              </p>
              <div className="space-y-0.5">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  const active = screen === item.id;
                  return (
                    <button
                      key={item.id}
                      onClick={() => setScreen(item.id)}
                      className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-xl text-xs font-medium transition cursor-pointer ${
                        active
                          ? "bg-indigo-600 text-white shadow-sm"
                          : "text-slate-300 hover:bg-slate-800/80 hover:text-white"
                      }`}
                    >
                      <Icon className="h-4 w-4 shrink-0" />
                      <span className="truncate">{item.label}</span>
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>

        <div className="p-4 border-t border-slate-800 text-xs space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-slate-400">AI Mode</span>
            <span
              className={`px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                dashboard?.liveClaudeEnabled
                  ? "bg-emerald-500/20 text-emerald-300"
                  : "bg-amber-500/20 text-amber-300"
              }`}
            >
              {dashboard?.liveClaudeEnabled ? "Live Claude" : "Demo Mode"}
            </span>
          </div>
          <div className="flex items-center justify-between pt-1">
            <div className="truncate">
              <p className="font-semibold text-white truncate">{session.name}</p>
              <p className="text-[10px] text-slate-400 truncate">{session.email}</p>
            </div>
            <button
              onClick={() => void logout()}
              title="Sign Out"
              className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 cursor-pointer"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content Workspace */}
      <main className="flex-1 min-w-0 flex flex-col">
        {!dashboard?.liveClaudeEnabled && (
          <div className="bg-amber-50 border-b border-amber-200 px-6 py-2 text-xs text-amber-900 flex items-center justify-between">
            <span>
              <strong>Explicit Demo Mode Active:</strong> <code>ANTHROPIC_API_KEY</code> is not configured. Deterministic demo outputs are explicitly labeled and never disguised as live Claude responses.
            </span>
            <button onClick={() => setScreen("settings")} className="font-semibold underline cursor-pointer">
              Model Settings
            </button>
          </div>
        )}

        <div className="flex-1 p-6 lg:p-8 max-w-7xl w-full mx-auto">
          {screen === "dashboard" && (
            <MainDashboardScreen
              data={dashboard}
              loading={dashLoading}
              onRefresh={() => void loadDashboard()}
              onNavigate={setScreen}
            />
          )}
          {screen === "kb-chat" && <KnowledgeChatScreen />}
          {screen === "kb-ingest" && <IngestionMonitorScreen />}
          {screen === "kb-escalations" && <EscalationManagementScreen />}
          {screen === "inbox" && (
            <InboxManagementScreen
              emails={emails}
              onSelectEmail={setSelectedEmail}
              onRefresh={async () => {
                await loadEmails();
                await loadDashboard();
              }}
              onNavigate={setScreen}
            />
          )}
          {screen === "email-detail" && (
            <EmailDetailEditorScreen
              email={selectedEmail}
              onUpdated={async (id) => {
                await loadEmails(id);
                await loadDashboard();
              }}
            />
          )}
          {screen === "feedback" && <FeedbackLearningScreen />}
          {screen === "meeting-upload" && (
            <MeetingUploadScreen
              transcripts={transcripts}
              selectedId={selectedTranscriptId}
              bundle={bundle}
              onSelectTranscript={selectTranscript}
              onRefreshList={async () => {
                await loadTranscripts();
                await loadDashboard();
              }}
            />
          )}
          {screen === "requirements" && <RequirementExtractionScreen bundle={bundle} />}
          {screen === "feasibility" && <ProductFeasibilityScreen bundle={bundle} />}
          {screen === "scope" && <ScopeBuilderScreen bundle={bundle} />}
          {screen === "estimation" && <EstimationViewScreen bundle={bundle} />}
          {screen === "proposal" && (
            <ProposalGeneratorScreen
              bundle={bundle}
              onReload={async () => {
                if (selectedTranscriptId) await selectTranscript(selectedTranscriptId);
                await loadDashboard();
              }}
            />
          )}
          {screen === "scope-diff" && <ScopeComparisonScreen transcripts={transcripts} />}
          {screen === "approvals" && (
            <ApprovalManagementScreen
              bundle={bundle}
              onReload={async () => {
                if (selectedTranscriptId) await selectTranscript(selectedTranscriptId);
                await loadTranscripts();
                await loadDashboard();
              }}
            />
          )}
          {screen === "evals" && <EvaluationDashboardScreen data={dashboard} />}
          {screen === "settings" && <SettingsConfigScreen />}
        </div>
      </main>
    </div>
  );
}
