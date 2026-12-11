import { NextRequest, NextResponse } from "next/server";

const ALLOWED_GET = new Set([
  "/health",
  "/ingestion/status",
  "/ingestion/runs",
  "/articles",
  "/escalations",
  "/metrics",
  "/prompts",
  "/evals/results",
]);

function getBaseAndHeaders() {
  const base = (process.env.TASK1_URL || "http://localhost:8001").replace(/\/+$/, "");
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (process.env.INTERNAL_API_KEY) headers["X-API-Key"] = process.env.INTERNAL_API_KEY;
  return { base, headers };
}

export async function GET(req: NextRequest) {
  const endpoint = new URL(req.url).searchParams.get("path") || "/health";
  const cleanPath = endpoint.split("?")[0] || "/health";
  if (!ALLOWED_GET.has(cleanPath)) {
    return NextResponse.json({ error: "Unsupported KB endpoint" }, { status: 400 });
  }
  const { base, headers } = getBaseAndHeaders();
  try {
    const res = await fetch(`${base}${endpoint}`, { headers, cache: "no-store", signal: AbortSignal.timeout(10000) });
    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch (err) {
    return NextResponse.json(
      { error: `Task 1 Knowledge Brain unreachable: ${err instanceof Error ? err.message : "network error"}` },
      { status: 503 }
    );
  }
}

export async function POST(req: NextRequest) {
  const body = (await req.json()) as { path?: string; payload?: unknown };
  const targetPath = body.path || "/query";
  const allowed =
    targetPath === "/query" ||
    targetPath === "/ingestion/run" ||
    targetPath === "/escalations" ||
    targetPath === "/prompts/update" ||
    targetPath === "/prompts/rollback" ||
    /^\/escalations\/\d+\/resolve$/.test(targetPath);

  if (!allowed) {
    return NextResponse.json({ error: "Unsupported KB POST path" }, { status: 400 });
  }

  const { base, headers } = getBaseAndHeaders();
  try {
    const res = await fetch(`${base}${targetPath}`, {
      method: "POST",
      headers,
      body: JSON.stringify(body.payload ?? {}),
      signal: AbortSignal.timeout(30000),
    });
    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch (err) {
    return NextResponse.json(
      { error: `Task 1 Knowledge Brain call failed: ${err instanceof Error ? err.message : "network error"}` },
      { status: 503 }
    );
  }
}
