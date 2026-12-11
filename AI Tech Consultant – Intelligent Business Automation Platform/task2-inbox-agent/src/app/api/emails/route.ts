import { NextRequest, NextResponse } from "next/server";
import { getDb } from "@/db/store";
import { ensureSeededEmails } from "@/services/inbox_agent";

export async function GET(req: NextRequest) {
  ensureSeededEmails();
  const db = getDb();
  const { searchParams } = new URL(req.url);
  const category = searchParams.get("category") || "";
  const search = (searchParams.get("search") || "").trim().toLowerCase();

  const rows = db.prepare("SELECT * FROM emails ORDER BY id ASC").all() as Array<Record<string, unknown>>;
  const filtered = rows.filter((r) => {
    const cat = String(r.predicted_category || r.expected_category || "");
    if (category && category !== "all" && cat !== category) return false;
    if (search) {
      const hay = `${r.sender_name} ${r.sender_email} ${r.subject} ${r.body}`.toLowerCase();
      if (!hay.includes(search)) return false;
    }
    return true;
  });

  const formatted = filtered.map((r) => ({
    ...r,
    sources: JSON.parse(String(r.sources_json || "[]")),
    needs_human_approval: Boolean(r.needs_human_approval),
    sent_simulated: Boolean(r.sent_simulated),
    injection_flagged: Boolean(r.injection_flagged),
    is_demo: Boolean(r.is_demo),
  }));

  return NextResponse.json({ emails: formatted, total: formatted.length });
}

export async function POST(req: NextRequest) {
  ensureSeededEmails();
  const body = (await req.json()) as {
    sender_name?: string;
    sender_email?: string;
    subject?: string;
    body?: string;
  };
  if (!body.sender_name || !body.sender_email || !body.subject || !body.body) {
    return NextResponse.json({ error: "All fields are required." }, { status: 400 });
  }

  const db = getDb();
  const extId = `custom-${Date.now()}`;
  const now = new Date().toISOString();
  const info = db
    .prepare(
      `INSERT INTO emails (
        external_id, sender_name, sender_email, subject, body, received_at,
        expected_category, expected_risk, important_facts, expected_behavior
      ) VALUES (?, ?, ?, ?, ?, ?, 'how_to', 'low', 'Customer submitted live email', 'Classify & ground via Task 1 KB')`
    )
    .run(extId, body.sender_name, body.sender_email, body.subject, body.body, now);

  return NextResponse.json({ id: Number(info.lastInsertRowid), external_id: extId });
}
