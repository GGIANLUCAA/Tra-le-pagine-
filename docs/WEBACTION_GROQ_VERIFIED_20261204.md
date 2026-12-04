# WebAction — Groq verified transport, 2026-12-04

Status: live API pilot PASSED, not a fully autonomous supervisor.

Use the existing repository Actions secret `Groqagent` (mapped to GROQ_API_KEY only in the authorized job). Never expose it in logs, requests committed to Git, chat or artifacts. Use the documented curl transport in `tools/webaction/groq_supervisor.py`; do not revert to urllib for Groq. No spoofed headers, proxy changes, automatic retries or redirects. No paid fallback or new scheduled task. Free-plan billing is not independently verified by the API quota headers.

Evidence: both the original inference run 47321112283 and catalog-only run 47321663397 returned HTTP 403 with urllib. After PR #423 switched to documented curl, same secret configuration, main push 11b5ceb3771f62d9ed796ec06b0094a33256cc18, run 47324507467 completed successfully, both policy and live jobs. Catalog reachable, model openai/gpt-oss-20b listed, inference succeeded. Five synthetic decisions matched expectations: CONTINUE, STOP, ALTERNATE_SOURCE, RETRY_ONCE, HOLD. 405 ms measured inference request latency, 432 prompt + 200 completion = 632 total tokens; 2 API calls (catalog and inference). Response headers reported 999 remaining requests and 7359 remaining tokens; these are a snapshot, not a guarantee of future quota. Artifact 15835347353, ZIP digest sha256:3476c969d9238b0f2af888b88ea30895543b7f0473cd170d696d7e0b70d9625d (expires 2026-12-11).

Run: https://github.com/GGIANLUCAA/Tra-le-pagine-/actions/runs/47324507467
Transport documentation: https://console.groq.com/docs/quickstart

For reuse: validate structured inputs and outputs, independently enforce permissions and budgets, stop on access denial and quota exhaustion. The pilot has only synthetic cases; do not treat it as validation of arbitrary project states. Next gate: bounded real checkpoint decision, then allowlisted execution and verified receipt, without modifying existing project engines or introducing recurring work. No authenticated ChatGPT session, chat-reading or message injection has been demonstrated. PR #422 local fallback is still open and conflicts with updated workflow; do not merge without reconciliation.
