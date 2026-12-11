import { NextRequest, NextResponse } from "next/server";
import { recordHumanReviewDecision } from "@/feedback/learning";
import { ensureSeededEmails } from "@/services/inbox_agent";
import { ReviewActionSchema } from "@/services/schemas";

export async function POST(
  req: NextRequest,
  context: { params: Promise<{ id: string }> }
) {
  ensureSeededEmails();
  const { id } = await context.params;
  const emailId = Number(id);

  const rawBody: unknown = await req.json();
  const parsed = ReviewActionSchema.safeParse(rawBody);
  if (!parsed.success) {
    return NextResponse.json({ error: parsed.error.flatten() }, { status: 400 });
  }

  try {
    const out = recordHumanReviewDecision({
      emailId,
      action: parsed.data.action,
      finalReply: parsed.data.final_reply,
      feedbackReason: parsed.data.feedback_reason,
      reviewer: parsed.data.reviewer,
    });
    return NextResponse.json(out);
  } catch (err) {
    return NextResponse.json(
      { error: err instanceof Error ? err.message : "Review failed" },
      { status: 404 }
    );
  }
}
