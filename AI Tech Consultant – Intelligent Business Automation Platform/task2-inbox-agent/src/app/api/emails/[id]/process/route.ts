import { NextRequest, NextResponse } from "next/server";
import { getDb } from "@/db/store";
import { ensureSeededEmails, processEmailWithAgent } from "@/services/inbox_agent";
import { ToneOption } from "@/services/schemas";

export async function POST(
  req: NextRequest,
  context: { params: Promise<{ id: string }> }
) {
  ensureSeededEmails();
  const { id } = await context.params;
  const emailId = Number(id);
  const db = getDb();

  const row = db.prepare("SELECT * FROM emails WHERE id = ?").get(emailId) as Record<string, unknown> | undefined;
  if (!row) {
    return NextResponse.json({ error: "Email not found" }, { status: 404 });
  }

  let bodyOpts: { tone?: ToneOption; model?: string } = {};
  try {
    bodyOpts = (await req.json()) as { tone?: ToneOption; model?: string };
  } catch {
    bodyOpts = {};
  }

  const result = await processEmailWithAgent({
    senderName: String(row.sender_name),
    subject: String(row.subject),
    body: String(row.body),
    tone: bodyOpts.tone,
    model: bodyOpts.model,
  });

  const now = new Date().toISOString();
  db.prepare(
    `UPDATE emails SET
      predicted_category = ?, summary = ?, suggested_reply = ?, sources_json = ?,
      kb_status = ?, risk_level = ?, urgency = ?, sentiment = ?, intent = ?, next_action = ?,
      needs_human_approval = ?, injection_flagged = ?, model_version = ?, prompt_version = ?,
      is_demo = ?, processed_at = ?
     WHERE id = ?`
  ).run(
    result.draft.category,
    result.draft.summary,
    result.draft.suggested_reply,
    JSON.stringify(result.draft.sources),
    result.kb.status,
    result.draft.risk_level,
    result.draft.urgency,
    result.draft.sentiment,
    result.draft.intent,
    result.draft.next_action,
    result.draft.needs_human_approval ? 1 : 0,
    result.injectionFlagged ? 1 : 0,
    result.modelUsed,
    result.promptVersion,
    result.isDemo ? 1 : 0,
    now,
    emailId
  );

  return NextResponse.json({
    email_id: emailId,
    draft: result.draft,
    kb_status: result.kb.status,
    kb_error: result.kb.error_detail,
    injection_flagged: result.injectionFlagged,
    model_used: result.modelUsed,
    prompt_version: result.promptVersion,
    is_demo: result.isDemo,
    latency_ms: result.latencyMs,
    safety_reasons: result.safetyReasons,
  });
}
