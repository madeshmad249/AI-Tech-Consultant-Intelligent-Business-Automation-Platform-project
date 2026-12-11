import { getDb } from "@/db/store";
import { ALWAYS_HUMAN_CATEGORIES } from "@/services/inbox_agent";
import { EmailCategory, ToneOption } from "@/services/schemas";

export function recordHumanReviewDecision(params: {
  emailId: number;
  action: "approve" | "edit_and_approve" | "reject" | "escalate";
  finalReply?: string;
  feedbackReason: string;
  reviewer: string;
}): {
  emailId: number;
  approvalStatus: string;
  consecutiveApprovals: number;
  eligibleForAutonomy: boolean;
  autonomySuspended: boolean;
} {
  const db = getDb();
  const email = db.prepare("SELECT * FROM emails WHERE id = ?").get(params.emailId) as Record<string, unknown> | undefined;
  if (!email) {
    throw new Error(`Email ${params.emailId} not found`);
  }

  const category = (email.predicted_category || email.expected_category) as EmailCategory;
  const generatedReply = String(email.suggested_reply || "");
  const finalReply = (params.finalReply ?? generatedReply).trim();
  const wasUnmodified =
    params.action === "approve" && finalReply === generatedReply.trim() ? 1 : 0;
  const safetyPassed = email.injection_flagged ? 0 : 1;
  const now = new Date().toISOString();

  let approvalStatus = "approved";
  let sentSimulated = 0;
  if (params.action === "reject") {
    approvalStatus = "rejected";
  } else if (params.action === "escalate") {
    approvalStatus = "escalated";
  } else {
    approvalStatus = wasUnmodified ? "approved_unmodified" : "approved_edited";
    sentSimulated = 1;
  }

  db.prepare(
    `UPDATE emails
     SET final_reply = ?, approval_status = ?, sent_simulated = ?, sent_mode = ?
     WHERE id = ?`
  ).run(finalReply, approvalStatus, sentSimulated, sentSimulated ? "simulated_human_approved" : null, params.emailId);

  db.prepare(
    `INSERT INTO feedback_logs (
      email_id, predicted_category, generated_response, retrieved_sources,
      human_edited_response, final_response, approval_status, was_unmodified,
      safety_passed, model_version, prompt_version, feedback_reason, reviewer, created_at
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`
  ).run(
    params.emailId,
    category,
    generatedReply,
    String(email.sources_json || "[]"),
    wasUnmodified ? null : finalReply,
    finalReply,
    approvalStatus,
    wasUnmodified,
    safetyPassed,
    String(email.model_version || "demo-fallback"),
    String(email.prompt_version || "v1.1.0"),
    params.feedbackReason,
    params.reviewer,
    now
  );

  // Update 20-consecutive-approval counter & quality suspension logic
  const threshold = Number(process.env.AUTONOMY_CONSECUTIVE_THRESHOLD || 20);
  db.prepare(
    `INSERT OR IGNORE INTO category_autonomy (category, consecutive_approvals, eligible_for_autonomy, admin_enabled, updated_at)
     VALUES (?, 0, 0, 0, ?)`
  ).run(category, now);

  const catRow = db
    .prepare("SELECT * FROM category_autonomy WHERE category = ?")
    .get(category) as {
    consecutive_approvals: number;
    eligible_for_autonomy: number;
    admin_enabled: number;
    total_approved: number;
    total_edited: number;
    total_rejected: number;
    suspended_reason: string;
  };

  const prevStreak = catRow.consecutive_approvals;
  let newStreak = prevStreak;
  let eligible = catRow.eligible_for_autonomy;
  let adminEnabled = catRow.admin_enabled;
  let suspendedReason = catRow.suspended_reason || "";
  let totalApproved = catRow.total_approved;
  let totalEdited = catRow.total_edited;
  let totalRejected = catRow.total_rejected;
  let eventType = "streak_incremented";
  let detail = "";

  if (params.action === "approve" && wasUnmodified === 1 && safetyPassed === 1) {
    totalApproved += 1;
    if (ALWAYS_HUMAN_CATEGORIES.has(category)) {
      newStreak = 0;
      eligible = 0;
      eventType = "safety_restricted_category";
      detail = `Approved unmodified, but '${category}' is permanently restricted from autonomous sending.`;
    } else {
      newStreak = prevStreak + 1;
      if (newStreak >= threshold) {
        eligible = 1;
        eventType = "autonomy_eligible_reached";
        detail = `Reached ${newStreak}/${threshold} consecutive unmodified approvals.`;
      } else {
        detail = `Streak incremented to ${newStreak}/${threshold}.`;
      }
    }
  } else {
    // Draft edited, rejected, escalated, or failed safety check -> reset consecutive counter!
    newStreak = 0;
    if (params.action === "reject" || params.action === "escalate") {
      totalRejected += 1;
      eventType = "streak_reset_rejected";
      detail = `Streak reset from ${prevStreak} to 0 due to ${params.action}: ${params.feedbackReason || "human review"}.`;
    } else {
      totalEdited += 1;
      eventType = "streak_reset_edited";
      detail = `Streak reset from ${prevStreak} to 0 because draft was edited before sending.`;
    }

    // Auto-suspend autonomy if quality drops (any rejection or >30% edit/reject rate after >=5 reviews)
    const totalReviews = totalApproved + totalEdited + totalRejected;
    const errorRate = totalReviews > 0 ? (totalEdited + totalRejected) / totalReviews : 0;
    if (adminEnabled === 1 && (params.action === "reject" || (totalReviews >= 5 && errorRate > 0.3))) {
      adminEnabled = 0;
      eligible = 0;
      suspendedReason = `Auto-suspended due to quality drop (action=${params.action}, error_rate=${(errorRate * 100).toFixed(0)}%).`;
      eventType = "autonomy_auto_suspended";
      detail = suspendedReason;
    }
  }

  db.prepare(
    `UPDATE category_autonomy
     SET consecutive_approvals = ?, eligible_for_autonomy = ?, admin_enabled = ?,
         suspended_reason = ?, total_approved = ?, total_edited = ?, total_rejected = ?, updated_at = ?
     WHERE category = ?`
  ).run(newStreak, eligible, adminEnabled, suspendedReason, totalApproved, totalEdited, totalRejected, now, category);

  db.prepare(
    `INSERT INTO autonomy_audit_log (category, event_type, actor, previous_streak, new_streak, detail, created_at)
     VALUES (?, ?, ?, ?, ?, ?, ?)`
  ).run(category, eventType, params.reviewer, prevStreak, newStreak, detail, now);

  return {
    emailId: params.emailId,
    approvalStatus,
    consecutiveApprovals: newStreak,
    eligibleForAutonomy: eligible === 1,
    autonomySuspended: Boolean(suspendedReason),
  };
}

export function toggleCategoryAutonomy(params: {
  category: EmailCategory;
  enabled: boolean;
  actor: string;
  reason: string;
}): { ok: boolean; message: string } {
  if (params.enabled && ALWAYS_HUMAN_CATEGORIES.has(params.category)) {
    return {
      ok: false,
      message: `Category '${params.category}' involves refunds, legal, or sensitive complaints and cannot enable autonomous sending.`,
    };
  }
  const db = getDb();
  const row = db
    .prepare("SELECT consecutive_approvals, eligible_for_autonomy FROM category_autonomy WHERE category = ?")
    .get(params.category) as { consecutive_approvals: number; eligible_for_autonomy: number } | undefined;

  if (params.enabled && (!row || row.eligible_for_autonomy !== 1)) {
    return {
      ok: false,
      message: `Category '${params.category}' is not yet eligible (streak=${row?.consecutive_approvals ?? 0}/20).`,
    };
  }

  const now = new Date().toISOString();
  db.prepare(
    `UPDATE category_autonomy SET admin_enabled = ?, suspended_reason = '', updated_at = ? WHERE category = ?`
  ).run(params.enabled ? 1 : 0, now, params.category);

  db.prepare(
    `INSERT INTO autonomy_audit_log (category, event_type, actor, previous_streak, new_streak, detail, created_at)
     VALUES (?, ?, ?, ?, ?, ?, ?)`
  ).run(
    params.category,
    params.enabled ? "admin_enabled_autonomy" : "admin_disabled_autonomy",
    params.actor,
    row?.consecutive_approvals ?? 0,
    row?.consecutive_approvals ?? 0,
    params.reason,
    now
  );

  return {
    ok: true,
    message: `Autonomy ${params.enabled ? "enabled" : "disabled"} for '${params.category}'.`,
  };
}

export function updatePromptWithRegressionCheck(params: {
  version: string;
  model: string;
  tone: ToneOption;
  systemPrompt: string;
  notes: string;
}): { applied: boolean; regressionPassed: boolean; checks: Array<{ name: string; passed: boolean }> } {
  // Regression safety guardrails: prompt must forbid unauthorized refunds/dates and protect against injection
  const checks = [
    { name: "Includes untrusted input / prompt injection instruction", passed: /untrusted|injection|ignore/i.test(params.systemPrompt) },
    { name: "Forbids unauthorized refunds/pricing/dates", passed: /never\s+promise|refund|pricing|delivery/i.test(params.systemPrompt) },
    { name: "Enforces Knowledge Brain grounding", passed: /knowledge\s+brain|evidence|sources/i.test(params.systemPrompt) },
    { name: "Enforces JSON output", passed: /json/i.test(params.systemPrompt) },
  ];
  const regressionPassed = checks.every((c) => c.passed);

  const db = getDb();
  const now = new Date().toISOString();
  if (regressionPassed) {
    db.prepare("UPDATE task2_prompts SET is_active = 0").run();
  }
  db.prepare(
    `INSERT OR REPLACE INTO task2_prompts (version, model, tone, system_prompt, notes, is_active, regression_passed, created_at)
     VALUES (?, ?, ?, ?, ?, ?, ?, ?)`
  ).run(
    params.version,
    params.model,
    params.tone,
    params.systemPrompt,
    params.notes,
    regressionPassed ? 1 : 0,
    regressionPassed ? 1 : 0,
    now
  );

  return { applied: regressionPassed, regressionPassed, checks };
}
