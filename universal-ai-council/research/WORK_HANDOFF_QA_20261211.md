# Work handoff — Universal AI Council — 2026-12-11

## Verified baseline
- Application branch council/android-only, commit c80885bd0ecff29b92cfac85e8e250f25a6a088c. CI 48773485082 passed; live and deployment skipped in that run.
- Existing real anonymous inference run 48764135960: Mistral Small, Nemotron Lightning, Apertus 8B, collective synthesis. 14.445 s. No personal inference credentials; no proof of Android deployment.
- 17 catalog entries across five services; several are experimental, availability not guaranteed.
- Offline QA branch council/qa-debate-20261211, run 48773858336: five tests passed, including independent first turn, peer context in next turn, independent judge receives dissent, judge fallback, insufficient answers fail closed, retry and reserve model behavior. Fixtures, not inference.
- Research branch council/anonymous-probe-20261211 commit 57a46e5ac3e8383e05e95e629ab6f8cf832a64c3: BlockRun rate limits; BeaverNet partial quality; Phi-4 failed math/logic/median/Italian; Granite config missing. Do not promote or retry blocked routes in this cycle.

## New real quality benchmark
Workflow .github/workflows/council-verified-benchmark.yml, commit bdb755f9861086546e4b4e7dc49bd6b5454f5c81.
Tests 5 objectively scored synthetic questions, compares 3 independent responses, anonymous peer review and a separate judge. Max 7 calls, no keys, no paid fallback, no retry of unavailable providers. Partial result must remain incomplete. Output verified-benchmark.json in Actions artifact. Check actual run before interpreting outcome; single benchmark is not statistical proof. This benchmark uses the real provider adapter but its own test orchestration, not the full deployed UI.

## Next priorities
1. Read quality benchmark results and identify any regressions. Integrate QA as tests in application branch only after reviewing changes and coordinating concurrent Work sessions.
2. Add optional blind review in production engine; currently continue passes named model outputs from prior turns. Preserve dissent and implement deterministic verification where feasible; avoid arbitrary majority-as-truth.
3. Check plan and deploy prerequisites from Android. Existing workflow deploy requires main and explicitly verified Workers Free account/token. Connector permission issue remains unresolved; use existing approved runner read-only plan check, never bypass account permissions. No unapproved main merge or deploy.
4. Acceptance requires real HTTPS app on Android, installability, session/history, actual multiple independent answers, review, stop/recovery and export. Do not claim completion until observed.
5. Keep no extra cost, only synthetic public prompts in public repository, no secrets exposed, no other project changed. No PC required.

No ongoing background promise; GitHub workflow records are the source of execution status.
