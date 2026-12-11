import { NextRequest, NextResponse } from "next/server";
import { isLiveClaudeConfigured } from "@/services/claude_adapter";
import { getActivePromptConfig } from "@/services/inbox_agent";

export async function GET() {
  const activePrompt = getActivePromptConfig();
  return NextResponse.json({
    liveClaudeEnabled: isLiveClaudeConfigured(),
    llmMode: process.env.LLM_MODE || "auto",
    primaryModel: process.env.CLAUDE_PRIMARY_MODEL || "claude-sonnet-4-20250514",
    fastModel: process.env.CLAUDE_FAST_MODEL || "claude-3-5-haiku-20241022",
    visionModel: process.env.CLAUDE_VISION_MODEL || "claude-sonnet-4-20250514",
    companyName: process.env.COMPANY_NAME || "Brilliant Directories Consulting",
    activeTone: activePrompt.tone,
    autonomyThreshold: Number(process.env.AUTONOMY_CONSECUTIVE_THRESHOLD || 20),
    defaultHourlyRate: Number(process.env.DEFAULT_HOURLY_RATE || 150),
    defaultCurrency: process.env.DEFAULT_CURRENCY || "USD",
    apiKeyConfigured: isLiveClaudeConfigured(),
  });
}

export async function POST(req: NextRequest) {
  const body = (await req.json()) as {
    primaryModel?: string;
    fastModel?: string;
    defaultHourlyRate?: number;
    defaultCurrency?: string;
    llmMode?: string;
  };
  if (body.primaryModel) process.env.CLAUDE_PRIMARY_MODEL = body.primaryModel;
  if (body.fastModel) process.env.CLAUDE_FAST_MODEL = body.fastModel;
  if (body.defaultHourlyRate) process.env.DEFAULT_HOURLY_RATE = String(body.defaultHourlyRate);
  if (body.defaultCurrency) process.env.DEFAULT_CURRENCY = body.defaultCurrency;
  if (body.llmMode && ["auto", "demo", "live"].includes(body.llmMode)) {
    process.env.LLM_MODE = body.llmMode;
  }
  return GET();
}
