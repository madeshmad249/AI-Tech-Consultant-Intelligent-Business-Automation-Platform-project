import { NextRequest, NextResponse } from "next/server";

const COOKIE_NAME = "aitc_session";

export async function GET(req: NextRequest) {
  const raw = req.cookies.get(COOKIE_NAME)?.value;
  if (!raw) {
    return NextResponse.json({ authenticated: false, user: null });
  }
  try {
    const parsed = JSON.parse(Buffer.from(raw, "base64url").toString("utf-8")) as {
      email: string;
      name: string;
      role: string;
    };
    return NextResponse.json({ authenticated: true, user: parsed });
  } catch {
    return NextResponse.json({ authenticated: false, user: null });
  }
}

export async function POST(req: NextRequest) {
  const body = (await req.json()) as { action?: string; email?: string; password?: string; name?: string };
  if (body.action === "logout") {
    const res = NextResponse.json({ authenticated: false });
    res.cookies.delete(COOKIE_NAME);
    return res;
  }

  const email = (body.email || "").trim();
  const password = (body.password || "").trim();
  if (!email || !email.includes("@") || password.length < 4) {
    return NextResponse.json(
      { error: "Please enter a valid email and password (min 4 characters)." },
      { status: 400 }
    );
  }

  const user = {
    email,
    name: body.name?.trim() || email.split("@")[0] || "Consultant",
    role: "Senior AI Tech Consultant",
  };
  const token = Buffer.from(JSON.stringify(user), "utf-8").toString("base64url");
  const res = NextResponse.json({ authenticated: true, user });
  res.cookies.set(COOKIE_NAME, token, {
    httpOnly: true,
    sameSite: "lax",
    path: "/",
    maxAge: 60 * 60 * 24 * 7,
  });
  return res;
}
