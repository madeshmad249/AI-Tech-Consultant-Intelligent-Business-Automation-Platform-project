import { z } from "zod";

export const EmailCategorySchema = z.enum([
  "how_to",
  "troubleshooting",
  "project_request",
  "refund_cancellation",
  "complaint",
  "quote_request",
  "follow_up",
]);

export type EmailCategory = z.infer<typeof EmailCategorySchema>;

export const RiskLevelSchema = z.enum(["low", "medium", "high", "critical"]);
export type RiskLevel = z.infer<typeof RiskLevelSchema>;

export const UrgencySchema = z.enum(["low", "normal", "high", "urgent"]);
export type Urgency = z.infer<typeof UrgencySchema>;

export const SentimentSchema = z.enum(["positive", "neutral", "frustrated", "angry"]);
export type Sentiment = z.infer<typeof SentimentSchema>;

export const ToneOptionSchema = z.enum([
  "professional_warm",
  "concise_technical",
  "executive_formal",
]);
export type ToneOption = z.infer<typeof ToneOptionSchema>;

export const KnowledgeCitationSchema = z.object({
  article_id: z.number().nullable().optional(),
  article_title: z.string(),
  article_url: z.string(),
  section: z.string().default("Overview"),
  score: z.number(),
  excerpt: z.string().default(""),
});

export const KnowledgeQueryResultSchema = z.object({
  answer: z.string(),
  citations: z.array(KnowledgeCitationSchema).default([]),
  confidence: z.number().default(0),
  insufficient_evidence: z.boolean().default(false),
  is_demo: z.boolean().default(true),
});

export const DraftOutputSchema = z.object({
  category: EmailCategorySchema,
  summary: z.string().min(5),
  suggested_reply: z.string().min(10),
  sources: z.array(
    z.object({
      title: z.string(),
      url: z.string(),
      score: z.number().optional(),
    })
  ),
  risk_level: RiskLevelSchema,
  needs_human_approval: z.boolean(),
  next_action: z.string().min(3),
  intent: z.string().default("support_inquiry"),
  urgency: UrgencySchema.default("normal"),
  sentiment: SentimentSchema.default("neutral"),
});

export type DraftOutput = z.infer<typeof DraftOutputSchema>;

export const ReviewActionSchema = z.object({
  action: z.enum(["approve", "edit_and_approve", "reject", "escalate"]),
  final_reply: z.string().optional(),
  feedback_reason: z.string().default(""),
  reviewer: z.string().min(2).default("Support Lead"),
});

export const AutonomyToggleSchema = z.object({
  category: EmailCategorySchema,
  enabled: z.boolean(),
  actor: z.string().default("admin"),
  reason: z.string().default("Admin dashboard toggle"),
});
