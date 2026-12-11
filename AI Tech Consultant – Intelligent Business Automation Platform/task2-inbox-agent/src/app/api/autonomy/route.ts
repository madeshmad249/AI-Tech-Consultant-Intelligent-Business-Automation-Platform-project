import { NextRequest, NextResponse } from "next/server";
import { getDb } from "@/db/store";
import { toggleCategoryAutonomy } from "@/feedback/learning";
import { ensureSeededEmails } from "@/services/inbox_agent";
import { AutonomyToggleSchema } from "@/services/schemas";

export async function GET() {
  ensureSeededEmails();
  const db = getDb();
  const categories = db.prepare("SELECT * FROM category_autonomy ORDER BY category ASC").all();
  const auditLogs = db.prepare("SELECT * FROM autonomy_audit_log ORDER BY id DESC LIMIT 40").all();
  const feedbackLogs = db.prepare("SELECT * FROM feedback_logs ORDER BY id DESC LIMIT 40").all();

  return NextResponse.json({ categories, auditLogs, feedbackLogs });
}

export async function POST(req: NextRequest) {
  ensureSeededEmails();
  const body: unknown = await req.json();
  const parsed = AutonomyToggleSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json({ error: parsed.error.flatten() }, { status: 400 });
  }

  const res = toggleCategoryAutonomy(parsed.data);
  if (!res.ok) {
    return NextResponse.json({ error: res.message }, { status: 400 });
  }
  return NextResponse.json(res);
}
