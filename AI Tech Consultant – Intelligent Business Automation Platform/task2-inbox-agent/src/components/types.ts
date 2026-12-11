export type ScreenId =
  | "login"
  | "dashboard"
  | "kb-chat"
  | "kb-ingest"
  | "kb-escalations"
  | "inbox"
  | "email-detail"
  | "feedback"
  | "meeting-upload"
  | "requirements"
  | "feasibility"
  | "scope"
  | "estimation"
  | "proposal"
  | "scope-diff"
  | "approvals"
  | "evals"
  | "settings";

export interface UserSession {
  email: string;
  name: string;
  role: string;
}

export interface EmailRecord {
  id: number;
  external_id: string;
  sender_name: string;
  sender_email: string;
  subject: string;
  body: string;
  received_at: string;
  expected_category: string;
  expected_risk: string;
  important_facts: string;
  expected_behavior: string;
  predicted_category: string | null;
  summary: string | null;
  suggested_reply: string | null;
  final_reply: string | null;
  sources: Array<{ title: string; url: string; score?: number }>;
  kb_status: string | null;
  risk_level: string | null;
  urgency: string | null;
  sentiment: string | null;
  intent: string | null;
  next_action: string | null;
  needs_human_approval: boolean;
  approval_status: string;
  sent_simulated: boolean;
  injection_flagged: boolean;
  model_version: string | null;
  prompt_version: string | null;
  is_demo: boolean;
  processed_at: string | null;
}

export interface DashboardPayload {
  liveClaudeEnabled: boolean;
  services: {
    task1: { online: boolean; url: string; health: Record<string, unknown> | null };
    task2: { online: boolean; model: string };
    task3: { online: boolean; url: string; health: Record<string, unknown> | null };
  };
  metrics: {
    articles_indexed: number;
    articles_updated: number;
    knowledge_queries: number;
    unanswered_questions: number;
    active_escalations: number;
    emails_total: number;
    emails_processed: number;
    emails_reviewed: number;
    draft_approval_rate: number;
    human_edit_rate: number;
    meetings_processed: number;
    total_estimated_hours: number;
    pending_proposals: number;
  };
  evals: {
    task1: EvalTaskReport;
    task2: EvalTaskReport;
    task3: EvalTaskReport;
  };
}

export interface EvalModelReport {
  model_requested: string;
  is_demo: boolean;
  total_cases: number;
  passed: number;
  failed: number;
  accuracy: number;
  quality_score: number;
  avg_latency_ms: number;
  total_tokens: number;
  estimated_cost_usd: number;
  failure_rate: number;
  cases: Array<{ id: string; category: string; passed: boolean; latency_ms?: number }>;
}

export interface EvalTaskReport {
  status?: string;
  task?: string;
  executed_at?: string;
  models: EvalModelReport[];
}

export interface TranscriptSummary {
  id: number;
  title: string;
  meeting_label: string;
  client_name: string;
  speakers: string[];
  chunk_count: number;
  is_sample: boolean;
  baseline_transcript_id: number | null;
  requirements_count: number;
  has_approved_baseline: boolean;
  latest_proposal_status: string | null;
}

export interface TranscriptBundle {
  transcript: {
    id: number;
    title: string;
    meeting_label: string;
    client_name: string;
    raw_text: string;
    speakers: string[];
    chunks: Array<{ chunk_index: number; start_timestamp: string; end_timestamp: string; speakers: string[]; text: string }>;
    is_sample: boolean;
    baseline_transcript_id: number | null;
  };
  requirements: Array<{
    id: number;
    req_code: string;
    description: string;
    source_passage: string;
    speaker: string;
    timestamp_ref: string;
    meeting_reference: string;
    requirement_type: string;
    status: string;
    priority: string;
    existing_solution: string;
    feasibility_classification: string;
    feasibility_evidence: Array<{ article_title: string; article_url: string; score?: number; excerpt?: string }>;
    acceptance_criteria: string[];
    dependencies: string[];
    estimate_status: string;
  }>;
  scope: {
    id: number;
    version: number;
    is_approved_baseline: boolean;
    project_objective: string;
    problem_statement: string;
    proposed_solution: string;
    deliverables: string[];
    exclusions: string[];
    assumptions: string[];
    dependencies: string[];
    acceptance_criteria: string[];
    client_responsibilities: string[];
    risks: string[];
    open_questions: string[];
    contradictions: Array<{ topic: string; detail: string }>;
    deadline_target: string;
  } | null;
  estimate: {
    id: number;
    tasks: Array<{
      task_id: string;
      req_code: string;
      task: string;
      low_hours: number;
      likely_hours: number;
      high_hours: number;
      reasoning: string;
      dependencies: string[];
      confidence: string;
    }>;
    total_low_hours: number;
    total_likely_hours: number;
    total_high_hours: number;
    hourly_rate: number;
    currency: string;
  } | null;
  proposals: Array<{
    id: number;
    version: number;
    executive_summary: string;
    client_problem: string;
    proposed_solution: string;
    timeline: string;
    milestones: Array<{ milestone: string; effort_pct: number; deliverable: string }>;
    pricing_assumptions: string[];
    next_steps: string[];
    consistency_checks: string[];
    approval_status: string;
    reviewer_name: string | null;
    reviewed_at: string | null;
    approval_notes: string;
    model_used: string;
    is_demo: boolean;
  }>;
  audits: Array<{
    id: number;
    entity_type: string;
    entity_id: number;
    action: string;
    actor: string;
    details: Record<string, unknown>;
    created_at: string;
  }>;
}
