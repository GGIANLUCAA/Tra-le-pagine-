-- Additive candidate migration, not applied automatically.
-- Caption attempts are bound to an existing locked production job.
CREATE TABLE IF NOT EXISTS reels_caption_intents (
 page TEXT NOT NULL, work TEXT NOT NULL, fingerprint TEXT NOT NULL,
 video TEXT NOT NULL, locale TEXT NOT NULL CHECK(locale IN ('it_IT','en_US','es_ES','fr_FR','de_DE','pt_BR')),
 sha TEXT NOT NULL CHECK(length(sha)=64 AND sha NOT GLOB '*[^0-9a-f]*'),
 state TEXT NOT NULL DEFAULT 'INTENT' CHECK(state IN ('INTENT','ACK')),
 PRIMARY KEY(page,video,locale), FOREIGN KEY(page,work) REFERENCES reels_jobs(page,work)
);
CREATE TRIGGER IF NOT EXISTS reels_caption_claim_guard BEFORE INSERT ON reels_caption_intents
WHEN NEW.state!='INTENT' OR NOT EXISTS(
 SELECT 1 FROM reels_jobs j JOIN reels_page_lock l ON l.page=j.page AND l.work=j.work AND l.fingerprint=j.fingerprint
 WHERE j.page=NEW.page AND j.work=NEW.work AND j.fingerprint=NEW.fingerprint AND j.video=NEW.video AND j.state='COVER_VERIFIED'
)
BEGIN SELECT RAISE(ABORT,'CAPTION_JOB_NOT_READY'); END;
CREATE TRIGGER IF NOT EXISTS reels_caption_ack_guard BEFORE UPDATE ON reels_caption_intents
WHEN OLD.state!='INTENT' OR NEW.state!='ACK' OR NEW.page!=OLD.page OR NEW.work!=OLD.work OR NEW.fingerprint!=OLD.fingerprint OR NEW.video!=OLD.video OR NEW.locale!=OLD.locale OR NEW.sha!=OLD.sha
 OR NOT EXISTS(SELECT 1 FROM reels_jobs j JOIN reels_page_lock l ON l.page=j.page AND l.work=j.work AND l.fingerprint=j.fingerprint
 WHERE j.page=OLD.page AND j.work=OLD.work AND j.fingerprint=OLD.fingerprint AND j.video=OLD.video AND j.state='COVER_VERIFIED')
BEGIN SELECT RAISE(ABORT,'CAPTION_ACK_INVALID'); END;
CREATE TRIGGER IF NOT EXISTS reels_caption_no_delete BEFORE DELETE ON reels_caption_intents
BEGIN SELECT RAISE(ABORT,'CAPTION_HISTORY_IMMUTABLE'); END;
