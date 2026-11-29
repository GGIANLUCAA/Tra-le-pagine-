-- Dedicated D1 ledger extension; no credentials or media in this database.
-- Historical observations are distinct from new publication jobs.
CREATE TABLE IF NOT EXISTS reels_history (
 page TEXT NOT NULL, video TEXT NOT NULL, post TEXT NOT NULL,
 work TEXT NOT NULL, title TEXT NOT NULL, observed_at TEXT NOT NULL,
 PRIMARY KEY(page,video), UNIQUE(page,post)
);
CREATE TABLE IF NOT EXISTS reels_qa_receipts (
 page TEXT NOT NULL, work TEXT NOT NULL, revision INTEGER NOT NULL,
 state TEXT NOT NULL, evidence_json TEXT NOT NULL,
 created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(page,work,revision),
 FOREIGN KEY(page,work) REFERENCES reels_jobs(page,work),
 CHECK(length(evidence_json)<=8192)
);
CREATE TRIGGER IF NOT EXISTS reels_qa_insert_guard BEFORE INSERT ON reels_qa_receipts
WHEN NOT EXISTS(SELECT 1 FROM reels_jobs j WHERE j.page=NEW.page AND j.work=NEW.work AND j.revision+1=NEW.revision)
BEGIN SELECT RAISE(ABORT,'QA_REVISION_MISMATCH'); END;
CREATE TRIGGER IF NOT EXISTS reels_qa_no_update BEFORE UPDATE ON reels_qa_receipts
BEGIN SELECT RAISE(ABORT,'QA_HISTORY_IMMUTABLE'); END;
CREATE TRIGGER IF NOT EXISTS reels_qa_no_delete BEFORE DELETE ON reels_qa_receipts
BEGIN SELECT RAISE(ABORT,'QA_HISTORY_IMMUTABLE'); END;
CREATE TABLE IF NOT EXISTS reels_page_lock (
 page TEXT PRIMARY KEY, work TEXT NOT NULL, fingerprint TEXT NOT NULL,
 acquired TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
-- Non-expiring lock. Do not steal after a timeout; reconcile first.
-- Lock release only after a confirmed terminal/scheduled state by the coordinator.
CREATE TRIGGER IF NOT EXISTS reels_lock_release_guard BEFORE DELETE ON reels_page_lock
WHEN NOT EXISTS(SELECT 1 FROM reels_jobs j WHERE j.page=OLD.page AND j.work=OLD.work AND j.fingerprint=OLD.fingerprint AND j.state IN ('SCHEDULE_CONFIRMED','POST_REVIEW_PENDING','PUBLISHED_VERIFIED'))
BEGIN SELECT RAISE(ABORT,'LOCK_RECONCILIATION_REQUIRED'); END;
CREATE TRIGGER IF NOT EXISTS reels_lock_no_update BEFORE UPDATE ON reels_page_lock
BEGIN SELECT RAISE(ABORT,'LOCK_IMMUTABLE'); END;
