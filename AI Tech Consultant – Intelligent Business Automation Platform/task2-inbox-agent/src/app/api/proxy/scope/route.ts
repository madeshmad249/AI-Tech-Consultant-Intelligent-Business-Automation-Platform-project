import { NextRequest, NextResponse } from "next/server";

function getBase() {
  return (process.env.TASK3_URL || "http://localhost:8003").replace(/\/+$/, "");
}

export async function GET(req: NextRequest) {
  const endpoint = new URL(req.url).searchParams.get("path") || "/transcripts";
  const allowed =
    endpoint === "/health" ||
    endpoint === "/transcripts" ||
    endpoint === "/metrics" ||
    endpoint === "/evals/results" ||
    /^\/transcripts\/\d+$/.test(endpoint);

  if (!allowed) {
    return NextResponse.json({ error: "Unsupported Task 3 endpoint" }, { status: 400 });
  }

  try {
    const res = await fetch(`${getBase()}${endpoint}`, { cache: "no-store", signal: AbortSignal.timeout(10000) });
    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch (err) {
    return NextResponse.json(
      { error: `Task 3 Meeting-to-Scope unreachable: ${err instanceof Error ? err.message : "network error"}` },
      { status: 503 }
    );
  }
}

export async function POST(req: NextRequest) {
  const contentType = req.headers.get("content-type") || "";
  const base = getBase();

  if (contentType.includes("multipart/form-data")) {
    try {
      const formData = await req.formData();
      const res = await fetch(`${base}/transcripts/upload`, {
        method: "POST",
        body: formData,
        signal: AbortSignal.timeout(20000),
      });
      const data = await res.json();
      return NextResponse.json(data, { status: res.status });
    } catch (err) {
      return NextResponse.json(
        { error: `Upload failed: ${err instanceof Error ? err.message : "network error"}` },
        { status: 503 }
      );
    }
  }

  const body = (await req.json()) as { path?: string; payload?: unknown };
  const targetPath = body.path || "/transcripts";
  const allowed =
    targetPath === "/transcripts" ||
    targetPath === "/scope/compare" ||
    /^\/transcripts\/\d+\/process$/.test(targetPath) ||
    /^\/proposals\/\d+\/(approve|send)$/.test(targetPath);

  if (!allowed) {
    return NextResponse.json({ error: "Unsupported Task 3 POST path" }, { status: 400 });
  }

  try {
    const res = await fetch(`${base}${targetPath}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body.payload ?? {}),
      signal: AbortSignal.timeout(45000),
    });
    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch (err) {
    return NextResponse.json(
      { error: `Task 3 Meeting-to-Scope call failed: ${err instanceof Error ? err.message : "network error"}` },
      { status: 503 }
    );
  }
}
