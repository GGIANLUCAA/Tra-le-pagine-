-- Private D1 only. Never publish metrics in GitHub logs or artifacts.
CREATE TABLE IF NOT EXISTS reels_insights_snapshots (
 page TEXT NOT NULL, run_id TEXT NOT NULL, observed_at TEXT NOT NULL,
 report_json TEXT NOT NULL CHECK(length(report_json)<=200000),
 PRIMARY KEY(page,run_id)
);
