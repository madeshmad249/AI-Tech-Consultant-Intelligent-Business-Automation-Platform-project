import fs from "node:fs";
import path from "node:path";
import { NextResponse } from "next/server";
import { getDb } from "@/db/store";
import { isLiveClaudeConfigured } from "@/services/claude_adapter";
import { ensureSeededEmails } from "@/services/inbox_agent";

async function safeFetchJson(url: string): Promise<Record<string, unknown> | null> {
  try {
    const res = await fetch(url, { signal: AbortSignal.timeout(3500), cache: "no-store" });
    if (!res.ok) return null;
    return (await res.json()) as Record<string, unknown>;
  } catch {
    return null;
  }
}

export async function GET() {
  ensureSeededEmails();
  const db = getDb();

  const task1Url = (process.env.TASK1_URL || "http://localhost:8001").replace(/\/+$/, "");
  const task3Url = (process.env.TASK3_URL || "http://localhost:8003").replace(/\/+$/, "");

  const [kbMetrics, kbHealth, scopeMetrics, scopeHealth] = await Promise.all([
    safeFetchJson(`${task1Url}/metrics`),
    safeFetchJson(`${task1Url}/health`),
    safeFetchJson(`${task3Url}/metrics`),
    safeFetchJson(`${task3Url}/health`),
  ]);

  const emailTotal = (db.prepare("SELECT COUNT(*) as c FROM emails").get() as { c: number }).c;
  const emailProcessed = (db.prepare("SELECT COUNT(*) as c FROM emails WHERE processed_at IS NOT NULL").get() as { c: number }).c;
  const feedbackRows = db.prepare("SELECT approval_status, was_unmodified FROM feedback_logs").all() as Array<{
    approval_status: string;
    was_unmodified: number;
  }>;

  const totalReviewed = feedbackRows.length;
  const approvedCount = feedbackRows.filter((f) => f.approval_status.startsWith("approved")).length;
  const editedCount = feedbackRows.filter((f) => f.approval_status === "approved_edited").length;
  const draftApprovalRate = totalReviewed > 0 ? Number(((approvedCount / totalReviewed) * 100).toFixed(1)) : 0;
  const humanEditRate = totalReviewed > 0 ? Number(((editedCount / totalReviewed) * 100).toFixed(1)) : 0;

  // Read executed eval files if present
  const dataDir = path.resolve(process.cwd(), "..", "data");
  const readEval = (file: string) => {
    const p = path.join(dataDir, file);
    if (!fs.existsSync(p)) return { status: "PENDING", models: [] };
    try {
      return JSON.parse(fs.readFileSync(p, "utf-8"));
    } catch {
      return { status: "PENDING", models: [] };
    }
  };

  return NextResponse.json({
    liveClaudeEnabled: isLiveClaudeConfigured(),
    services: {
      task1: { online: Boolean(kbHealth), health: kbHealth, url: task1Url },
      task2: { online: true, model: process.env.CLAUDE_PRIMARY_MODEL || "claude-sonnet-4-20250514" },
      task3: { online: Boolean(scopeHealth), health: scopeHealth, url: task3Url },
    },
    metrics: {
      articles_indexed: kbMetrics?.articles_indexed ?? 0,
      articles_updated: kbMetrics?.articles_updated ?? 0,
      knowledge_queries: kbMetrics?.knowledge_queries ?? 0,
      unanswered_questions: kbMetrics?.unanswered_questions ?? 0,
      active_escalations: kbMetrics?.active_escalations ?? 0,
      emails_total: emailTotal,
      emails_processed: emailProcessed,
      emails_reviewed: totalReviewed,
      draft_approval_rate: draftApprovalRate,
      human_edit_rate: humanEditRate,
      meetings_processed: scopeMetrics?.meetings_processed ?? 0,
      total_estimated_hours: scopeMetrics?.total_estimated_hours ?? 0,
      pending_proposals: scopeMetrics?.pending_proposals ?? 0,
    },
    evals: {
      task1: readEval("task1_eval_results.json"),
      task2: readEval("task2_eval_results.json"),
      task3: readEval("task3_eval_results.json"),
    },
  });
}
