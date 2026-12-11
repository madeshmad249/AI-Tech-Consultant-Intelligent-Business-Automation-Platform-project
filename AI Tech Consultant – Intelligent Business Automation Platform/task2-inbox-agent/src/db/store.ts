import fs from "node:fs";
import path from "node:path";
import { DatabaseSync } from "node:sqlite";

const DATA_DIR = path.resolve(process.cwd(), "..", "data");

let _db: DatabaseSync | null = null;
let _dbPath: string | null = null;

export function getDb(): DatabaseSync {
  const targetPath = process.env.TASK2_SQLITE_PATH || path.join(DATA_DIR, "inbox_agent.db");
  if (_db && _dbPath === targetPath) return _db;
  if (_db) {
    _db.close();
    _db = null;
  }
  fs.mkdirSync(path.dirname(targetPath), { recursive: true });
  _db = new DatabaseSync(targetPath);
  _dbPath = targetPath;
  _db.exec("PRAGMA journal_mode = WAL;");
  initSchema(_db);
  return _db;
}

function initSchema(db: DatabaseSync): void {
  db.exec(`
    CREATE TABLE IF NOT EXISTS emails (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      external_id TEXT UNIQUE NOT NULL,
      sender_name TEXT NOT NULL,
      sender_email TEXT NOT NULL,
      subject TEXT NOT NULL,
      body TEXT NOT NULL,
      received_at TEXT NOT NULL,
      expected_category TEXT NOT NULL,
      expected_risk TEXT NOT NULL,
      important_facts TEXT NOT NULL,
      expected_behavior TEXT NOT NULL,
      predicted_category TEXT,
      summary TEXT,
      suggested_reply TEXT,
      final_reply TEXT,
      sources_json TEXT DEFAULT '[]',
      kb_status TEXT,
      risk_level TEXT,
      urgency TEXT,
      sentiment TEXT,
      intent TEXT,
      next_action TEXT,
      needs_human_approval INTEGER DEFAULT 1,
      approval_status TEXT DEFAULT 'pending',
      sent_simulated INTEGER DEFAULT 0,
      sent_mode TEXT,
      injection_flagged INTEGER DEFAULT 0,
      model_version TEXT,
      prompt_version TEXT,
      is_demo INTEGER DEFAULT 1,
      processed_at TEXT
    );

    CREATE TABLE IF NOT EXISTS feedback_logs (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      email_id INTEGER NOT NULL,
      predicted_category TEXT NOT NULL,
      generated_response TEXT NOT NULL,
      retrieved_sources TEXT NOT NULL,
      human_edited_response TEXT,
      final_response TEXT NOT NULL,
      approval_status TEXT NOT NULL,
      was_unmodified INTEGER NOT NULL,
      safety_passed INTEGER NOT NULL,
      model_version TEXT NOT NULL,
      prompt_version TEXT NOT NULL,
      feedback_reason TEXT DEFAULT '',
      reviewer TEXT NOT NULL,
      created_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS category_autonomy (
      category TEXT PRIMARY KEY,
      consecutive_approvals INTEGER DEFAULT 0,
      eligible_for_autonomy INTEGER DEFAULT 0,
      admin_enabled INTEGER DEFAULT 0,
      suspended_reason TEXT DEFAULT '',
      total_approved INTEGER DEFAULT 0,
      total_edited INTEGER DEFAULT 0,
      total_rejected INTEGER DEFAULT 0,
      updated_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS autonomy_audit_log (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      category TEXT NOT NULL,
      event_type TEXT NOT NULL,
      actor TEXT NOT NULL,
      previous_streak INTEGER DEFAULT 0,
      new_streak INTEGER DEFAULT 0,
      detail TEXT NOT NULL,
      created_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS task2_prompts (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      version TEXT UNIQUE NOT NULL,
      model TEXT NOT NULL,
      tone TEXT NOT NULL,
      system_prompt TEXT NOT NULL,
      notes TEXT NOT NULL,
      is_active INTEGER DEFAULT 0,
      regression_passed INTEGER DEFAULT 1,
      created_at TEXT NOT NULL
    );
  `);
}
