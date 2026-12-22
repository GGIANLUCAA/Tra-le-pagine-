# Work handoff — independent evidence and quality register
Base: 0207286da05664fe5cafc13be291ebc68290626e, prior offline QA run 48784586708 (16/16).
New branch council/evidence-register-20261211. CI trigger commit 0c8147b5bdbea262cd86faa4b12d8dbf1c95858c. Check actual run before reporting results.

## Changes
- Persist explicit independent arithmetic/statistics/propositional-logic checks in separate round_evidence table before inference. No extra inference calls. Existing round rows remain readable. Checks are available through authenticated discussion API even when AI synthesis fails, provided the round started.
- Android UI renders readable evidence separately and includes it in Markdown exports. Existing summary text preserved for compatibility.
- Authenticated GET /api/quality returns the historical strict five-question benchmark with source run 48774349040, active catalog membership, format validity, and incomplete-review status. Nemotron Lightning 5/5, Mistral Small 2/5, Apertus invalid JSON (protocol score zero, not five semantic errors). No automatic ranking, no extrapolation, no dynamic scoring yet.
- Tests cover complete inference failure, storage restart, legacy round compatibility and quality provenance/authentication. Offline fixtures only.

## Next steps
Design repeatable, diverse blind benchmarks with sample counts and uncertainty, append-only evidence and per-model versions; distinguish availability from correctness. Avoid repeated calls to paused providers. For web-source verification, require concrete source URLs and externally obtained text, distinguish retrieval from claim verification, do not mark AI citations as verified merely because a URL exists. No extra costs or main-branch changes. Android deployment remains pending.
