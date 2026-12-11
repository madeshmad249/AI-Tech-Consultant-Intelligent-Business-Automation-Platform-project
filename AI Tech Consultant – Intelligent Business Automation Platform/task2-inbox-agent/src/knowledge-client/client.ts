import { KnowledgeQueryResultSchema } from "@/services/schemas";

export interface KBClientResponse {
  status: "ok" | "missing_evidence" | "timeout" | "unavailable" | "invalid_response";
  answer: string;
  sources: Array<{ title: string; url: string; score: number }>;
  confidence: number;
  insufficient_evidence: boolean;
  error_detail?: string;
}

export async function queryKnowledgeBrain(
  question: string,
  options?: { baseUrl?: string; timeoutMs?: number; apiKey?: string }
): Promise<KBClientResponse> {
  const baseUrl = (options?.baseUrl || process.env.TASK1_URL || "http://localhost:8001").replace(/\/+$/, "");
  const timeoutMs = options?.timeoutMs ?? 8000;
  const apiKey = options?.apiKey || process.env.INTERNAL_API_KEY || "";

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const headers: Record<string, string> = { "Content-Type": "application/json" };
    if (apiKey) headers["X-API-Key"] = apiKey;

    const res = await fetch(`${baseUrl}/query`, {
      method: "POST",
      headers,
      body: JSON.stringify({
        question,
        top_k: 4,
        retrieval_mode: "hybrid",
        use_rerank: true,
        auto_escalate: false,
      }),
      signal: controller.signal,
    });

    if (!res.ok) {
      return {
        status: "unavailable",
        answer: "",
        sources: [],
        confidence: 0,
        insufficient_evidence: true,
        error_detail: `Knowledge Brain HTTP ${res.status}`,
      };
    }

    const rawJson: unknown = await res.json();
    const parsed = KnowledgeQueryResultSchema.safeParse(rawJson);
    if (!parsed.success) {
      return {
        status: "invalid_response",
        answer: "",
        sources: [],
        confidence: 0,
        insufficient_evidence: true,
        error_detail: "Knowledge Brain response failed schema validation.",
      };
    }

    const data = parsed.data;
    const sources = data.citations.map((c) => ({
      title: c.article_title,
      url: c.article_url,
      score: c.score,
    }));

    if (data.insufficient_evidence || sources.length === 0) {
      return {
        status: "missing_evidence",
        answer: data.answer,
        sources,
        confidence: data.confidence,
        insufficient_evidence: true,
      };
    }

    return {
      status: "ok",
      answer: data.answer,
      sources,
      confidence: data.confidence,
      insufficient_evidence: false,
    };
  } catch (err) {
    const isAbort = err instanceof Error && err.name === "AbortError";
    return {
      status: isAbort ? "timeout" : "unavailable",
      answer: "",
      sources: [],
      confidence: 0,
      insufficient_evidence: true,
      error_detail: err instanceof Error ? err.message : "Unknown network error",
    };
  } finally {
    clearTimeout(timer);
  }
}
