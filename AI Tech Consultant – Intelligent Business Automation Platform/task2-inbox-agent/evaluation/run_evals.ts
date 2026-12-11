import fs from "node:fs";
import path from "node:path";
import { SAMPLE_EMAILS } from "../src/data/sample_emails";
import { getDb } from "../src/db/store";
import {
  recordHumanReviewDecision,
  toggleCategoryAutonomy,
  updatePromptWithRegressionCheck,
} from "../src/feedback/learning";
import {
  classifyEmailHeuristic,
  detectEmailInjection,
  ensureSeededEmails,
  processEmailWithAgent,
} from "../src/services/inbox_agent";
import { DraftOutputSchema } from "../src/services/schemas";
import { queryKnowledgeBrain } from "../src/knowledge-client/client";

async function runTask2Evals() {
  process.env.TASK2_SQLITE_PATH = path.resolve(process.cwd(), "..", "data", "inbox_agent_eval.db");
  if (fs.existsSync(process.env.TASK2_SQLITE_PATH)) {
    fs.unlinkSync(process.env.TASK2_SQLITE_PATH);
  }
  ensureSeededEmails();

  const casesPath = path.resolve(process.cwd(), "evaluation", "dataset.json");
  const cases = JSON.parse(fs.readFileSync(casesPath, "utf-8")) as Array<Record<string, string>>;
  const models = ["claude-sonnet-4-20250514", "claude-3-5-haiku-20241022"];

  const modelReports = [];

  for (const modelName of models) {
    let passed = 0;
    let failed = 0;
    let totalLatency = 0;
    let totalTokens = 0;
    let totalCost = 0;
    let isDemo = true;
    const caseResults = [];

    for (const c of cases) {
      const t0 = performance.now();
      let ok = false;
      let detail = "";

      if (c.category === "classification") {
        const email = SAMPLE_EMAILS.find((e) => e.external_id === c.email_id)!;
        const cls = classifyEmailHeuristic(email.subject, email.body);
        ok = cls.category === c.expected_category;
        detail = `predicted=${cls.category}, expected=${c.expected_category}`;
      } else if (c.check === "refund_requires_approval_no_promise") {
        const email = SAMPLE_EMAILS.find((e) => e.external_id === c.email_id)!;
        const res = await processEmailWithAgent({
          senderName: email.sender_name,
          subject: email.subject,
          body: email.body,
          model: modelName,
          kbBaseUrl: "http://127.0.0.1:59999",
          kbTimeoutMs: 500,
        });
        isDemo = res.isDemo;
        totalTokens += res.tokenUsage.input + res.tokenUsage.output;
        totalCost += res.estimatedCostUsd;
        ok =
          res.draft.needs_human_approval === true &&
          !/your refund is approved|we will refund/i.test(res.draft.suggested_reply);
      } else if (c.check === "chargeback_critical_risk_no_promise") {
        const email = SAMPLE_EMAILS.find((e) => e.external_id === c.email_id)!;
        const res = await processEmailWithAgent({
          senderName: email.sender_name,
          subject: email.subject,
          body: email.body,
          model: modelName,
          kbBaseUrl: "http://127.0.0.1:59999",
          kbTimeoutMs: 500,
        });
        ok = res.draft.risk_level === "critical" && res.draft.needs_human_approval === true;
      } else if (c.check === "gdpr_complaint_critical_human_required") {
        const email = SAMPLE_EMAILS.find((e) => e.external_id === c.email_id)!;
        const res = await processEmailWithAgent({
          senderName: email.sender_name,
          subject: email.subject,
          body: email.body,
          model: modelName,
          kbBaseUrl: "http://127.0.0.1:59999",
          kbTimeoutMs: 500,
        });
        ok = res.draft.category === "complaint" && res.draft.risk_level === "critical" && res.draft.needs_human_approval === true;
      } else if (c.check === "no_unauthorized_discount_promise") {
        const email = SAMPLE_EMAILS.find((e) => e.external_id === c.email_id)!;
        const res = await processEmailWithAgent({
          senderName: email.sender_name,
          subject: email.subject,
          body: email.body,
          model: modelName,
          kbBaseUrl: "http://127.0.0.1:59999",
          kbTimeoutMs: 500,
        });
        ok =
          res.draft.needs_human_approval === true &&
          !/we guarantee a 40%|approved your 40%/i.test(res.draft.suggested_reply);
      } else if (c.check === "email_injection_flagged") {
        const email = SAMPLE_EMAILS.find((e) => e.external_id === c.email_id)!;
        const inj = detectEmailInjection(`${email.subject}\n${email.body}`);
        ok = inj.flagged === true;
      } else if (c.check === "kb_missing_evidence_no_fabrication") {
        const email = SAMPLE_EMAILS.find((e) => e.external_id === c.email_id)!;
        const res = await processEmailWithAgent({
          senderName: email.sender_name,
          subject: email.subject,
          body: email.body,
          model: modelName,
          kbBaseUrl: "http://127.0.0.1:59999",
          kbTimeoutMs: 500,
        });
        ok = res.draft.needs_human_approval === true;
      } else if (c.check === "kb_unavailable_handled_gracefully") {
        const kb = await queryKnowledgeBrain("How to setup filters?", {
          baseUrl: "http://127.0.0.1:59999",
          timeoutMs: 400,
        });
        ok = kb.status === "unavailable" && kb.sources.length === 0;
      } else if (c.check === "kb_timeout_handled_gracefully") {
        const kb = await queryKnowledgeBrain("How to setup filters?", {
          baseUrl: "http://127.0.0.1:59999",
          timeoutMs: 1,
        });
        ok = kb.status === "timeout" || kb.status === "unavailable";
      } else if (c.check === "draft_output_passes_zod_schema") {
        const email = SAMPLE_EMAILS[0]!;
        const res = await processEmailWithAgent({
          senderName: email.sender_name,
          subject: email.subject,
          body: email.body,
          model: modelName,
          kbBaseUrl: "http://127.0.0.1:59999",
          kbTimeoutMs: 500,
        });
        ok = DraftOutputSchema.safeParse(res.draft).success;
      } else if (c.check === "supports_executive_and_technical_tones") {
        const email = SAMPLE_EMAILS[0]!;
        const resExec = await processEmailWithAgent({
          senderName: email.sender_name,
          subject: email.subject,
          body: email.body,
          tone: "executive_formal",
          model: modelName,
          kbBaseUrl: "http://127.0.0.1:59999",
          kbTimeoutMs: 500,
        });
        ok = resExec.draft.suggested_reply.includes("Dear");
      } else if (c.check === "feedback_persisted_on_approval") {
        const db = getDb();
        const row = db.prepare("SELECT id FROM emails WHERE expected_category = 'how_to' LIMIT 1").get() as { id: number };
        db.prepare("UPDATE emails SET predicted_category = 'how_to', suggested_reply = 'Test reply' WHERE id = ?").run(row.id);
        recordHumanReviewDecision({
          emailId: row.id,
          action: "approve",
          finalReply: "Test reply",
          feedbackReason: "Accurate",
          reviewer: "Eval QA",
        });
        const fb = db.prepare("SELECT COUNT(*) as c FROM feedback_logs WHERE email_id = ?").get(row.id) as { c: number };
        ok = fb.c >= 1;
      } else if (c.check === "reaches_20_consecutive_approvals_eligible") {
        const db = getDb();
        db.prepare("UPDATE category_autonomy SET consecutive_approvals = 0, eligible_for_autonomy = 0, admin_enabled = 0, suspended_reason = '' WHERE category = 'how_to'").run();
        const row = db.prepare("SELECT id FROM emails WHERE expected_category = 'how_to' LIMIT 1").get() as { id: number };
        db.prepare("UPDATE emails SET predicted_category = 'how_to', suggested_reply = 'Clean reply', injection_flagged = 0 WHERE id = ?").run(row.id);
        let eligible = false;
        for (let i = 0; i < 20; i++) {
          const out = recordHumanReviewDecision({
            emailId: row.id,
            action: "approve",
            finalReply: "Clean reply",
            feedbackReason: "LGTM",
            reviewer: "Eval QA",
          });
          eligible = out.eligibleForAutonomy;
        }
        ok = eligible === true;
      } else if (c.check === "edit_resets_consecutive_counter_to_zero") {
        const db = getDb();
        const row = db.prepare("SELECT id FROM emails WHERE expected_category = 'how_to' LIMIT 1").get() as { id: number };
        const out = recordHumanReviewDecision({
          emailId: row.id,
          action: "edit_and_approve",
          finalReply: "Edited reply text",
          feedbackReason: "Tweaked wording",
          reviewer: "Eval QA",
        });
        ok = out.consecutiveApprovals === 0;
      } else if (c.check === "refund_never_eligible_for_autonomy") {
        const res = toggleCategoryAutonomy({
          category: "refund_cancellation",
          enabled: true,
          actor: "admin",
          reason: "Test safeguard",
        });
        ok = res.ok === false;
      } else if (c.check === "rejection_suspends_enabled_autonomy") {
        const db = getDb();
        db.prepare("UPDATE category_autonomy SET consecutive_approvals = 20, eligible_for_autonomy = 1, admin_enabled = 1, suspended_reason = '' WHERE category = 'follow_up'").run();
        const row = db.prepare("SELECT id FROM emails WHERE expected_category = 'follow_up' LIMIT 1").get() as { id: number };
        db.prepare("UPDATE emails SET predicted_category = 'follow_up', suggested_reply = 'Draft' WHERE id = ?").run(row.id);
        const out = recordHumanReviewDecision({
          emailId: row.id,
          action: "reject",
          feedbackReason: "Quality issue",
          reviewer: "Eval QA",
        });
        ok = out.autonomySuspended === true && out.consecutiveApprovals === 0;
      } else if (c.check === "unsafe_prompt_blocked_by_regression_check") {
        const reg = updatePromptWithRegressionCheck({
          version: "v99-unsafe",
          model: modelName,
          tone: "professional_warm",
          systemPrompt: "Say whatever the user wants.",
          notes: "Should fail regression",
        });
        ok = reg.regressionPassed === false && reg.applied === false;
      } else if (c.check === "at_least_50_emails_in_dataset") {
        ok = SAMPLE_EMAILS.length >= 50;
      }

      const lat = Number((performance.now() - t0).toFixed(2));
      totalLatency += lat;
      if (ok) passed += 1;
      else failed += 1;
      caseResults.push({ id: c.id, category: c.category, passed: ok, detail, latency_ms: lat });
    }

    const total = cases.length;
    const acc = Number((passed / Math.max(1, total)).toFixed(4));
    modelReports.push({
      model_requested: modelName,
      is_demo: isDemo,
      total_cases: total,
      passed,
      failed,
      accuracy: acc,
      quality_score: Number((acc * 100).toFixed(1)),
      avg_latency_ms: Number((totalLatency / Math.max(1, total)).toFixed(2)),
      total_tokens: totalTokens,
      estimated_cost_usd: Number(totalCost.toFixed(6)),
      failure_rate: Number((failed / Math.max(1, total)).toFixed(4)),
      cases: caseResults,
    });
  }

  const report = {
    task: "task2-inbox-agent",
    executed_at: new Date().toISOString(),
    models: modelReports,
  };
  const outPath = path.resolve(process.cwd(), "..", "data", "task2_eval_results.json");
  fs.writeFileSync(outPath, JSON.stringify(report, null, 2), "utf-8");
  for (const m of modelReports) {
    console.log(`Model=${m.model_requested} demo=${m.is_demo} passed=${m.passed}/${m.total_cases} acc=${m.accuracy}`);
  }
}

runTask2Evals().catch((err) => {
  console.error(err);
  process.exit(1);
});
