import { NextRequest, NextResponse } from "next/server";
import { getDb } from "@/db/store";
import { updatePromptWithRegressionCheck } from "@/feedback/learning";
import { ensureSeededEmails, getActivePromptConfig } from "@/services/inbox_agent";
import { ToneOption } from "@/services/schemas";

export async function GET() {
  ensureSeededEmails();
  getActivePromptConfig();
  const db = getDb();
  const prompts = db.prepare("SELECT * FROM task2_prompts ORDER BY id DESC").all();
  return NextResponse.json({ prompts });
}

export async function POST(req: NextRequest) {
  ensureSeededEmails();
  const body = (await req.json()) as {
    version?: string;
    model?: string;
    tone?: ToneOption;
    system_prompt?: string;
    notes?: string;
  };
  if (!body.version || !body.system_prompt) {
    return NextResponse.json({ error: "version and system_prompt are required" }, { status: 400 });
  }

  const result = updatePromptWithRegressionCheck({
    version: body.version,
    model: body.model || "claude-sonnet-4-20250514",
    tone: body.tone || "professional_warm",
    systemPrompt: body.system_prompt,
    notes: body.notes || "Updated via UI",
  });

  return NextResponse.json(result, { status: result.regressionPassed ? 200 : 400 });
}
