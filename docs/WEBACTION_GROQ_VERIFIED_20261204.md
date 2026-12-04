# WebAction — Groq verified transport, 2026-12-04

Status: live API pilot PASSED, not a fully autonomous supervisor.

Use the existing repository Actions secret `Groqagent` (mapped to GROQ_API_KEY only in the authorized job). Never expose it in logs, requests committed to Git, chat or artifacts. Use the documented curl transport in `tools/webaction/groq_supervisor.py`; do not revert to urllib for Groq. No spoofed headers, proxy changes, automatic retries or redirects. No paid fallback or new scheduled task. Free-plan billing is not independently verified by the API quota headers.

Evidence: both the original inference run 47321112283 and catalog-only run 47321663397 returned HTTP 403 with urllib. After PR #423 switched to documented curl, same secret configuration, main push 11b5ceb3771f62d9ed796ec06b0094a33256cc18, run 47324507467 completed successfully, both policy and live jobs. Catalog reachable, model openai/gpt-oss-20b listed, inference succeeded. Five synthetic decisions matched expectations: CONTINUE, STOP, ALTERNATE_SOURCE, RETRY_ONCE, HOLD. 405 ms measured inference request latency, 432 prompt + 200 completion = 632 total tokens; 2 API calls (catalog and inference). Response headers reported 999 remaining requests and 7359 remaining tokens; these are a snapshot, not a guarantee of future quota. Artifact 15835347353, ZIP digest sha256:3476c969d9238b0f2af888b88ea30895543b7f0473cd170d696d7e0b70d9625d (expires 2026-12-11).

Run: https://github.com/GGIANLUCAA/Tra-le-pagine-/actions/runs/47324507467
Transport documentation: https://console.groq.com/docs/quickstart

For reuse: validate structured inputs and outputs, independently enforce permissions and budgets, stop on access denial and quota exhaustion. The pilot has only synthetic cases; do not treat it as validation of arbitrary project states. Next gate: bounded real checkpoint decision, then allowlisted execution and verified receipt, without modifying existing project engines or introducing recurring work. No authenticated ChatGPT session, chat-reading or message injection has been demonstrated. PR #422 local fallback is still open and conflicts with updated workflow; do not merge without reconciliation.

## Real decision-to-execution gate — PASSED (04 Dec 2026)

PR #424 merged as ee761a5246a9ae316bf3ba302b7c1e9ed6c2007f. Explicit one-shot request commit 7b93ac5169fe51cea8e2bf96e3a6c74fefdd87da. Run 47325228270: policy and live success, five offline cycle tests passed. IANA HTTP 200 -> Groq CHECK_MET (155 ms, 225 tokens) -> existing Playwright MET metadata HTTP 200, object 436535 -> Groq STOP (211 ms, 217 tokens). Two actual inference requests, 442 total tokens; live script step about 4.92 seconds excluding runner setup/browser installation. The reported last response quota was 998 requests and 7471 tokens remaining (snapshot only). Instructions in Italian are deterministic renderings of model-selected allowed actions, not unrestricted generated commands. The browser subprocess does not inherit Groq credentials. No images downloaded, publications, chat messages, recurring tasks or production-engine changes. Artifact 15835208329, ZIP sha256:ba97afb514c4f525468034510a4f25e3f526fdd39dc89207bd71ad2ec774f576.

Evidence: https://github.com/GGIANLUCAA/Tra-le-pagine-/actions/runs/47325228270

Next gate: verified structured checkpoint from a specific project, reviewed allowlisted action and validated actual resulting state. Do not equate this narrow two-probe test with general project autonomy or the ability to read/write existing ChatGPT conversations. No new schedule or automatic chat-control mechanism.

## Actual ArtDiscovery checkpoint review — PASSED (04 Dec 2026)

PR #426 merged 7a7f870b6642883534d8386ee10f3a585094732c; request commit c0519557cd1f3bd391bc9bc1394473614e2e926c. Run 47329014152 policy/live jobs succeeded. Read-only GitHub API verified completed ArtDiscovery run 47302370592, exact branch and commit, archive job and required steps. Groq chose CHECK_REPORT (231 ms, 327 tokens); verified unexpired artifact 15826952406, 183990 bytes, reported digest sha256:497df8f29a0fd6c67d939d973b718299619f27f7ffbea8ce31955e7277b46ac9, matching run/commit. Groq then selected STOP_REVIEW (235 ms, 326 tokens). Total 2 inference requests, 653 tokens, 466 ms combined decision latency, about 1.52 s live review step excluding runner preparation. Source archive logs separately confirmed 134 tests, 147 verified previews, 147 local gallery entries, 5 local originals, 8641709 bytes and zero cloud writes. The supervisor verified artifact metadata, not ZIP contents. Durable storage and deployed private gallery not verified by that historical run; project_complete remains false. No actual production-engine changes or uploads. Review receipt artifact 15839001221, ZIP digest sha256:13f3453afe854c532c09595e5925b40452bf299c51472ce145411838f9297ffb.

Evidence: https://github.com/GGIANLUCAA/Tra-le-pagine-/actions/runs/47329014152

The one-shot mode is pinned to this historical checkpoint, not a general live monitor; do not infer current storage or gallery state from it. Next gate: generalized bounded checkpoint adapters and real authorized project actions, using fresh evidence. Existing ChatGPT conversation control is still unverified; no recurring workflow added.

## Multi-project latest-workflow review — PASSED (04 Dec 2026)

PR #427 merged 47a896aff68d927ad505fda1242cb4d3ced80af1. Initial live run 47331228495 verified ArtMotion artifact metadata and ArtVision jobs but held ArtDiscovery because its latest identity probe had no artifact. PR #428 merged 03f7765b17483749695243146a0f1e433c13948e, adding mode detection for proven sole successful identity/offline jobs while retaining artifact requirements for archive runs. Seven project supervisor regression tests passed via CI. Corrected live request 7f1b1fa676bcf3b722e5ff57531b444ce2c81f99, run 47331469529: policy and live success. One Groq inference, 405 ms, 638 tokens; live step about 3.05 s excluding runner preparation. Latest registered workflow checks: ArtDiscovery 47328972918 IDENTITY_PROBE, six successful steps (other jobs skipped); ArtMotion 47329570428 artifact 15838571984, 4147752 bytes, reported digest verified by API metadata only; ArtVision 47329570422 job 145029427976, seven passed steps, zero failed. No media contents verified, no production writes, no new schedule, no ChatGPT message. All three reviews passed, not all three projects completed.

Evidence: https://github.com/GGIANLUCAA/Tra-le-pagine-/actions/runs/47331469529

Reuse through the existing workflow: create a single new unique file requests/webaction-groq/project-review-<unique-id>.json on main, in a commit containing only that file, with exact JSON {"version":1,"purpose":"registered_project_review","max_inference_calls":1}. Only registered workflows, metadata and fixed action choices; no arbitrary commands. Do not equate this with general live monitoring, actual media QA or autonomous continuation of existing ChatGPT conversations. Next useful work is integration of verified results with existing project handoffs and authorized bounded execution; the chat connection is still absent.
