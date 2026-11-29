-- Candidate isolated private D1 schema. NOT deployed.
-- Apply only to a dedicated database after billing and access review.
-- Never store tokens, signed URLs, media bytes or private approval contents.
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS reels_jobs (
  page TEXT NOT NULL, work TEXT NOT NULL, fingerprint TEXT NOT NULL,
  slot INTEGER NOT NULL, state TEXT NOT NULL DEFAULT 'NEW',
  video TEXT, post TEXT, revision INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY(page,work),
  CHECK(length(fingerprint)=64),
  CHECK(state IN ('NEW','START_INTENT','SESSION_CREATED','UPLOAD_INTENT','UPLOAD_ACK','UPLOAD_VERIFIED','COVER_INTENT','COVER_ACK','COVER_VERIFIED','FINISH_INTENT','FINISH_ACK','SCHEDULE_CONFIRMED','POST_REVIEW_PENDING','PUBLISHED_VERIFIED','HOLD'))
);
CREATE TABLE IF NOT EXISTS reels_events (
  seq INTEGER PRIMARY KEY AUTOINCREMENT, page TEXT NOT NULL,
  work TEXT NOT NULL, revision INTEGER NOT NULL, state TEXT NOT NULL,
  created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(page,work,revision)
);
CREATE TABLE IF NOT EXISTS reels_permits (
  page TEXT NOT NULL, work TEXT NOT NULL, revision INTEGER NOT NULL,
  phase TEXT NOT NULL CHECK(phase IN ('START','UPLOAD','COVER','FINISH')),
  consumed INTEGER NOT NULL DEFAULT 0 CHECK(consumed IN (0,1)),
  PRIMARY KEY(page,work,phase),
  FOREIGN KEY(page,work) REFERENCES reels_jobs(page,work)
);
CREATE TRIGGER IF NOT EXISTS reels_slot_collision BEFORE INSERT ON reels_jobs
WHEN EXISTS(SELECT 1 FROM reels_jobs WHERE page=NEW.page AND abs(slot-NEW.slot)<3600)
BEGIN SELECT RAISE(ABORT,'LOCAL_SLOT_RESERVED'); END;
CREATE TRIGGER IF NOT EXISTS reels_initial_state BEFORE INSERT ON reels_jobs
WHEN NEW.state!='NEW' OR NEW.revision!=0 OR NEW.video IS NOT NULL OR NEW.post IS NOT NULL
BEGIN SELECT RAISE(ABORT,'INITIAL_STATE_INVALID'); END;
CREATE TRIGGER IF NOT EXISTS reels_log_initial AFTER INSERT ON reels_jobs
BEGIN INSERT INTO reels_events(page,work,revision,state) VALUES(NEW.page,NEW.work,NEW.revision,NEW.state); END;
CREATE TRIGGER IF NOT EXISTS reels_transition BEFORE UPDATE ON reels_jobs
WHEN NEW.page!=OLD.page OR NEW.work!=OLD.work OR NEW.fingerprint!=OLD.fingerprint OR NEW.slot!=OLD.slot
 OR NEW.revision!=OLD.revision+1
 OR (OLD.video IS NOT NULL AND NEW.video IS NOT OLD.video)
 OR (OLD.post IS NOT NULL AND NEW.post IS NOT OLD.post)
 OR (NEW.state IN ('SESSION_CREATED','UPLOAD_INTENT','UPLOAD_ACK','UPLOAD_VERIFIED','COVER_INTENT','COVER_ACK','COVER_VERIFIED','FINISH_INTENT','FINISH_ACK','SCHEDULE_CONFIRMED','POST_REVIEW_PENDING','PUBLISHED_VERIFIED') AND NEW.video IS NULL)
 OR (NEW.state IN ('SCHEDULE_CONFIRMED','POST_REVIEW_PENDING','PUBLISHED_VERIFIED') AND NEW.post IS NULL)
 OR (OLD.state IN ('START_INTENT','UPLOAD_INTENT','COVER_INTENT','FINISH_INTENT') AND NEW.state!='HOLD'
     AND NOT EXISTS(SELECT 1 FROM reels_permits p WHERE p.page=OLD.page AND p.work=OLD.work AND p.revision=OLD.revision AND p.phase=replace(OLD.state,'_INTENT','') AND p.consumed=1))
 OR NOT (
 (OLD.state='NEW' AND NEW.state='START_INTENT') OR
 (OLD.state='START_INTENT' AND NEW.state='SESSION_CREATED') OR
 (OLD.state='SESSION_CREATED' AND NEW.state='UPLOAD_INTENT') OR
 (OLD.state='UPLOAD_INTENT' AND NEW.state IN ('UPLOAD_ACK','UPLOAD_VERIFIED')) OR
 (OLD.state='UPLOAD_ACK' AND NEW.state='UPLOAD_VERIFIED') OR
 (OLD.state='UPLOAD_VERIFIED' AND NEW.state='COVER_INTENT') OR
 (OLD.state='COVER_INTENT' AND NEW.state IN ('COVER_ACK','COVER_VERIFIED')) OR
 (OLD.state='COVER_ACK' AND NEW.state='COVER_VERIFIED') OR
 (OLD.state='COVER_VERIFIED' AND NEW.state='FINISH_INTENT') OR
 (OLD.state='FINISH_INTENT' AND NEW.state IN ('FINISH_ACK','SCHEDULE_CONFIRMED')) OR
 (OLD.state='FINISH_ACK' AND NEW.state='SCHEDULE_CONFIRMED') OR
 (OLD.state IN ('SCHEDULE_CONFIRMED','POST_REVIEW_PENDING','PUBLISHED_VERIFIED') AND NEW.state IN ('POST_REVIEW_PENDING','PUBLISHED_VERIFIED')) OR
 (NEW.state='HOLD' AND OLD.state NOT IN ('PUBLISHED_VERIFIED','HOLD'))
 )
BEGIN SELECT RAISE(ABORT,'INVALID_TRANSITION'); END;
CREATE TRIGGER IF NOT EXISTS reels_log_transition AFTER UPDATE ON reels_jobs
BEGIN INSERT INTO reels_events(page,work,revision,state) VALUES(NEW.page,NEW.work,NEW.revision,NEW.state); END;
CREATE TRIGGER IF NOT EXISTS reels_intent_permit AFTER UPDATE ON reels_jobs
WHEN NEW.state IN ('START_INTENT','UPLOAD_INTENT','COVER_INTENT','FINISH_INTENT')
BEGIN INSERT INTO reels_permits(page,work,revision,phase) VALUES(NEW.page,NEW.work,NEW.revision,replace(NEW.state,'_INTENT','')); END;
CREATE TRIGGER IF NOT EXISTS reels_permit_consume BEFORE UPDATE ON reels_permits
WHEN OLD.consumed!=0 OR NEW.consumed!=1 OR NEW.page!=OLD.page OR NEW.work!=OLD.work OR NEW.phase!=OLD.phase OR NEW.revision!=OLD.revision
 OR NOT EXISTS(SELECT 1 FROM reels_jobs j WHERE j.page=OLD.page AND j.work=OLD.work AND j.revision=OLD.revision AND j.state=OLD.phase||'_INTENT')
BEGIN SELECT RAISE(ABORT,'PERMIT_INVALID_OR_CONSUMED'); END;
-- Coordinator must use a CAS UPDATE ... WHERE revision=? AND state=?,
-- check exactly one changed row, then atomically consume the matching permit
-- BEFORE external POST. An interrupted or uncertain write is never repeated.

CREATE TRIGGER IF NOT EXISTS reels_permit_insert_guard BEFORE INSERT ON reels_permits
WHEN NEW.consumed!=0 OR NOT EXISTS(SELECT 1 FROM reels_jobs j WHERE j.page=NEW.page AND j.work=NEW.work AND j.revision=NEW.revision AND j.state=NEW.phase||'_INTENT')
BEGIN SELECT RAISE(ABORT,'PERMIT_WITHOUT_INTENT'); END;
CREATE TRIGGER IF NOT EXISTS reels_permit_no_delete BEFORE DELETE ON reels_permits
BEGIN SELECT RAISE(ABORT,'PERMIT_HISTORY_IMMUTABLE'); END;
CREATE TRIGGER IF NOT EXISTS reels_job_no_delete BEFORE DELETE ON reels_jobs
BEGIN SELECT RAISE(ABORT,'JOB_HISTORY_IMMUTABLE'); END;
CREATE TRIGGER IF NOT EXISTS reels_event_no_update BEFORE UPDATE ON reels_events
BEGIN SELECT RAISE(ABORT,'EVENT_HISTORY_IMMUTABLE'); END;
CREATE TRIGGER IF NOT EXISTS reels_event_no_delete BEFORE DELETE ON reels_events
BEGIN SELECT RAISE(ABORT,'EVENT_HISTORY_IMMUTABLE'); END;
