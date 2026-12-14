# ArtVision — GPT Plus flow, 14 December 2026

Decision: reuse the existing private export, SHA cache, similarity triage and supervisor. No new cron or deployment. Do not spend Work/Codex allowance on repetitive photos without owner approval.

## Community references
- https://www.reddit.com/r/ChatGPT/comments/1smr8rr/turns_out_chatgpt_plus_can_run_a_whole_openclaw/ — self-reported persistent agents on Plus, small workloads, not a throughput guarantee.
- https://www.reddit.com/r/openclaw/comments/1s1vdwm/anyone_just_using_the_openai_subscription_oauth/ — mixed reports: working authentication, quota pressure, auth failures; use free providers for routine steps.
- https://github.com/DanielOu1208/gray-chatgpt — candidate for reviewing provider interfaces, not an installed or validated dependency.
- https://rivet.dev/guides/sign-in-with-chatgpt/ — persistent orchestration example, not validated here.
- https://github.com/openai/sign-in-with-chatgpt-devkit — official example; DevKit license is explicitly noncommercial, do not copy it into a potentially commercial workflow without permission.

## Official constraints
https://developers.openai.com/siwc/token-sharing-open-source
https://developers.openai.com/siwc/token-sharing-open-source/models-and-inference
https://developers.openai.com/siwc/token-sharing-open-source/profiles-and-sessions
https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations
https://help.openai.com/en/articles/20001625-understanding-chatgpt-and-codex-usage-limits

Official direct Responses endpoint, eligible model catalog, streaming with store false, wait for terminal response.completed. Do not use private backend endpoints, browser automation, session cookies, or credential sharing. Plan access is not unlimited; December shared usage changes and app limits apply. Instant chat's exception does not prove that any third-party route uses that same exception. Do not infer an independent Codex/Work allowance. Hosted integration eligibility and licence must be checked; no credentials on public GitHub or browser storage. No implementation or invocation of OAuth in this branch.

## Adapted production contract
1. Existing GitHub/Cloudflare inventory prepares private SHA-addressed batches. Deduplicate exact copies. Use technical similarity only as a shortlist; do not reject distinct subjects of one artwork.
2. Maintain queue outside public repository, independently of any model. Pending -> leased -> reviewed_provisional or retry/HOLD. Expired leases recover; unique SHA+rubric+provider/model version prevents repeated work. One owner per batch.
3. Default: free, eligible models only; if none verified, leave items pending. Optional GPT provider disabled until eligibility, permitted hosting and actual quota behavior verified with user consent. No paid fallback.
4. GPT evaluation should receive only the exact numbered crops and rubric, not thousands of historical messages. Start with 10-12 authentic crops; return exact IDs, short visual evidence and scores; validate coverage, no made-up IDs. Group size is a pilot value; preserve enough resolution for subject and emotion. Native QA before acceptance.
5. On 429 pause that provider until documented reset or permitted user action; no bypass, no other account rotation, no automatic credits. Continue local technical triage or authorized free provider. Model failures do not count as poor images.
6. R2 holds immutable evidence, provisional decisions and checkpoints. Never set globalComparisonComplete, curatedKeep, rightsVerified or publish_enabled solely from model output. Keep all originals, require native and global comparison for final gallery.
7. Mobile web panel should expose queue progress, real per-batch timing, failed jobs, provider quota and stop/resume. Host status must be distinguished from actual inference.

## Acceptance test
No live calls now. First test after explicit login and quota/hosting approval: record Settings > Usage before and after a small identical-image sample, record account-specific model list, latency, completed responses and visual accuracy, compare against owner choices. An observed unchanged usage meter alone does not establish a permanent exemption. If allowance shares with Codex/Work, do not enable bulk GPT processing. Retain Instant chat as manual batch option; no scraping or auto-clicking. Free model fallback remains separate. Current project remains unmodified in production.
