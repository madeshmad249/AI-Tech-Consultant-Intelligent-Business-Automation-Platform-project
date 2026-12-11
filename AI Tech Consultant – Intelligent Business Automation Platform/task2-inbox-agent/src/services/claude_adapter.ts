import Anthropic from "@anthropic-ai/sdk";

export interface ClaudeCompletionResult {
  text: string;
  model: string;
  provider: "anthropic" | "demo-fallback";
  isDemo: boolean;
  inputTokens: number;
  outputTokens: number;
  latencyMs: number;
  estimatedCostUsd: number;
}

const MODEL_PRICING: Record<string, { input: number; output: number }> = {
  "claude-sonnet-4-20250514": { input: 3.0, output: 15.0 },
  "claude-3-5-haiku-20241022": { input: 0.8, output: 4.0 },
};

export function isLiveClaudeConfigured(): boolean {
  const mode = (process.env.LLM_MODE || "auto").toLowerCase();
  if (mode === "demo") return false;
  const key = (process.env.ANTHROPIC_API_KEY || "").trim();
  return Boolean(key && !key.startsWith("your-"));
}

export async function completeWithClaude(params: {
  systemPrompt: string;
  userPrompt: string;
  model?: string;
  demoBuilder: (chosenModel: string) => string;
}): Promise<ClaudeCompletionResult> {
  const chosenModel = params.model || process.env.CLAUDE_PRIMARY_MODEL || "claude-sonnet-4-20250514";
  const start = performance.now();

  if (isLiveClaudeConfigured()) {
    try {
      const client = new Anthropic({
        apiKey: process.env.ANTHROPIC_API_KEY,
        timeout: Number(process.env.LLM_TIMEOUT_SECONDS || 45) * 1000,
      });
      const msg = await client.messages.create({
        model: chosenModel,
        max_tokens: Number(process.env.LLM_MAX_TOKENS || 2048),
        temperature: 0.2,
        system: params.systemPrompt,
        messages: [{ role: "user", content: params.userPrompt }],
      });

      const text = msg.content
        .filter((b): b is Anthropic.TextBlock => b.type === "text")
        .map((b) => b.text)
        .join("\n")
        .trim();

      const inTok = msg.usage?.input_tokens ?? 0;
      const outTok = msg.usage?.output_tokens ?? 0;
      const pricing = MODEL_PRICING[chosenModel] ?? { input: 3.0, output: 15.0 };
      const cost = Number(
        ((inTok / 1_000_000) * pricing.input + (outTok / 1_000_000) * pricing.output).toFixed(6)
      );

      return {
        text,
        model: chosenModel,
        provider: "anthropic",
        isDemo: false,
        inputTokens: inTok,
        outputTokens: outTok,
        latencyMs: Number((performance.now() - start).toFixed(2)),
        estimatedCostUsd: cost,
      };
    } catch {
      if ((process.env.LLM_MODE || "auto").toLowerCase() === "live") {
        throw new Error("Live Claude call failed in strict live mode.");
      }
    }
  }

  const demoText = params.demoBuilder(chosenModel);
  return {
    text: demoText,
    model: `demo-fallback (${chosenModel})`,
    provider: "demo-fallback",
    isDemo: true,
    inputTokens: Math.max(1, Math.floor((params.systemPrompt.length + params.userPrompt.length) / 4)),
    outputTokens: Math.max(1, Math.floor(demoText.length / 4)),
    latencyMs: Number((performance.now() - start).toFixed(2)),
    estimatedCostUsd: 0,
  };
}
