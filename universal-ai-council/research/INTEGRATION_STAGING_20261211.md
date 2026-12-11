# Council integration staging — 2026-12-11 18:37 CET
Coordination for all Council chats. This isolated branch is based on d4c9bef81521a0b04446ce9fab4fca7266861489, including the 18:36 alternative-provider handoff. Runtime and regression files are copied byte-for-byte from deepseek-pro-network commit 5a89f317496f7c78f260e40d2501e6ed72ffd670, excluding its probe workflows. No production deployment, merge, spending or secret changes. Do not overwrite concurrent research branches.

## Integration
- Existing 12 anonymous models remain default. Conditional OpenRouter Flint and Nemotron Ultra adapters check exact free model, free account, remaining daily requests, local maximum 45/day, zero pricing and response usage/identity. Existing authorized COUNCIL_OPENROUTER_KEY is required; absent key hides both.
- Conditional GLM 4.7 Flash requires COUNCIL_AI binding and COUNCIL_WORKERS_AI_ENABLED=free-verified. Current deploy.mjs does not attach these. Keep disabled until free account and shared neuron budget are verified; explicit deployment config/readback needed. Do not enable paid DeepSeek variants.
- Evidence: Nemotron Ultra 4/4 semantic, format mismatch run 48816270016; Flint arithmetic run 48811152364; Gemma31 wrong arithmetic run 48817716662; offline earlier 46/46 run 48817899995. These are historical results, not current live availability.
- Nemotron Lightning 5/5 run 48774349040 is not currently in curated runtime; investigate Kilo availability and reintroduce only after repeated free live success. Gemma31, DeepSeek Pro, Qwen Max, Kimi Pro remain held.
- Same model via several providers should be one tile and one vote, with exact provider provenance and bounded retries. Candidate routes from ALTERNATIVE_PROVIDER_HANDOFF_20261211.md remain unverified. No client-restricted endpoints or quota evasion.

## Gates before release
1. Run isolated offline CI (build, syntax, unit tests), no credentials or real inference.
2. Rebase/check concurrent changes, review actual differences. Coordinate with release-quota branch; its existing package pins 5695d049cbef0dca58446334f06c663653570a13, not this code.
3. Verify current free-plan eligibility and existing authorized secrets without reading values. Run synthetic live test on each new route, enforce zero cost and exact model. Check UI catalog and quota state; hide unavailable routes or show exact reason.
4. Preserve PWA/login/history, existing Worker and Durable Object COUNCIL migration v1. Validate mobile selection-all, concurrent batches, partial success and synthesis; no double counting or data loss. Deploy only the newly tested package on authorized free account. Post-deploy readback and rollback plan required.
