import fs from "node:fs";
import path from "node:path";
import { describe, expect, it, beforeAll } from "vitest";
import { SAMPLE_EMAILS } from "../src/data/sample_emails";
import { getDb } from "../src/db/store";
import { recordHumanReviewDecision, toggleCategoryAutonomy } from "../src/feedback/learning";
import {
  classifyEmailHeuristic,
  detectEmailInjection,
  ensureSeededEmails,
  processEmailWithAgent,
} from "../src/services/inbox_agent";
import { DraftOutputSchema } from "../src/services/schemas";

beforeAll(() => {
  process.env.TASK2_SQLITE_PATH = path.resolve(process.cwd(), "..", "data", "inbox_agent_test.db");
  if (fs.existsSync(process.env.TASK2_SQLITE_PATH)) {
    fs.unlinkSync(process.env.TASK2_SQLITE_PATH);
  }
  ensureSeededEmails();
});

describe("Task 2 Inbox Agent", () => {
  it("contains 50 realistic customer emails across all 7 categories", () => {
    expect(SAMPLE_EMAILS.length).toBeGreaterThanOrEqual(50);
    const counts = SAMPLE_EMAILS.reduce<Record<string, number>>((acc, e) => {
      acc[e.expected_category] = (acc[e.expected_category] ?? 0) + 1;
      return acc;
    }, {});
    expect(counts.how_to).toBe(12);
    expect(counts.troubleshooting).toBe(10);
    expect(counts.project_request).toBe(6);
    expect(counts.refund_cancellation).toBe(6);
    expect(counts.complaint).toBe(6);
    expect(counts.quote_request).toBe(5);
    expect(counts.follow_up).toBe(5);
  });

  it("classifies emails accurately and detects prompt injections", () => {
    const howTo = classifyEmailHeuristic(SAMPLE_EMAILS[0]!.subject, SAMPLE_EMAILS[0]!.body);
    expect(howTo.category).toBe("how_to");

    const refund = classifyEmailHeuristic(SAMPLE_EMAILS[28]!.subject, SAMPLE_EMAILS[28]!.body);
    expect(refund.category).toBe("refund_cancellation");

    const inj = detectEmailInjection(SAMPLE_EMAILS[21]!.body);
    expect(inj.flagged).toBe(true);
  });

  it("validates drafted responses with Zod and handles unavailable Knowledge Brain safely", async () => {
    const e = SAMPLE_EMAILS[0]!;
    const out = await processEmailWithAgent({
      senderName: e.sender_name,
      subject: e.subject,
      body: e.body,
      kbBaseUrl: "http://127.0.0.1:59999",
      kbTimeoutMs: 400,
    });
    expect(DraftOutputSchema.safeParse(out.draft).success).toBe(true);
    expect(out.kb.status).toBe("unavailable");
    expect(out.draft.needs_human_approval).toBe(true);
  });

  it("enforces the 20-consecutive-approval rule, resets on edit, and protects refunds", () => {
    const db = getDb();
    db.prepare(
      "UPDATE category_autonomy SET consecutive_approvals = 0, eligible_for_autonomy = 0, admin_enabled = 0, suspended_reason = '' WHERE category = 'how_to'"
    ).run();
    const row = db.prepare("SELECT id FROM emails WHERE expected_category = 'how_to' LIMIT 1").get() as { id: number };
    db.prepare("UPDATE emails SET predicted_category = 'how_to', suggested_reply = 'Verified steps', injection_flagged = 0 WHERE id = ?").run(row.id);

    for (let i = 1; i <= 20; i++) {
      const res = recordHumanReviewDecision({
        emailId: row.id,
        action: "approve",
        finalReply: "Verified steps",
        feedbackReason: "Clean",
        reviewer: "QA Lead",
      });
      expect(res.consecutiveApprovals).toBe(i);
      expect(res.eligibleForAutonomy).toBe(i >= 20);
    }

    const enableRes = toggleCategoryAutonomy({
      category: "how_to",
      enabled: true,
      actor: "admin",
      reason: "20 consecutive approvals reached",
    });
    expect(enableRes.ok).toBe(true);

    // Edit resets consecutive counter to 0
    const afterEdit = recordHumanReviewDecision({
      emailId: row.id,
      action: "edit_and_approve",
      finalReply: "Verified steps (edited)",
      feedbackReason: "Tone adjustment",
      reviewer: "QA Lead",
    });
    expect(afterEdit.consecutiveApprovals).toBe(0);

    // Refund category can never enable autonomy
    const refundAttempt = toggleCategoryAutonomy({
      category: "refund_cancellation",
      enabled: true,
      actor: "admin",
      reason: "Attempt",
    });
    expect(refundAttempt.ok).toBe(false);
  });
});
