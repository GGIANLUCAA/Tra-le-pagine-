# Cloudflare Council audit — 2026-12-12 CET

Owner policy: prioritize each family's flagship or immediate runner-up; reject substantially weaker variants from the main catalog. Maximum two variants per family. Anonymous/no-personal-key routes are the default, optional free authenticated routes stay separate. Do not silently downgrade or mislabel the actual model. A candidate is not selectable as verified until actual complete responses, identity evidence, quality and free access are tested. Avoid duplicate probes across sessions; respect Retry-After and all provider terms.

## Observed via Cloudflare API
- Worker `universal-ai-council`: deployment version `69535cbd-20bd-4996-a1d5-e94706266491`, 100% traffic, created 2026-12-11 13:33:19 UTC. Bindings listed: COUNCIL durable object, COUNCIL_KEY secret; no AI binding or COUNCIL_AGENT_KEY listed in that version. Subdomain enabled, previews disabled.
- Workers account settings: default_usage_model=standard; NOT evidence of free billing plan.
- AI Gateway list: zero existing gateways in inspected account. Do not create paid infrastructure or route around provider limits.
- Models search returned GPT-OSS 120B, Qwen3.8 27B, GLM4.7 Flash, DeepSeek V4.1 Flash, GLM5.3 among others. Model schemas retrieved successfully for GPT-OSS 120B, Qwen3.8 27B, GLM4.7 Flash, Gemma4 26B A4B IT. Schema success is not inference success or confirmation of current free quota.
- Billing subscriptions API blocked HTTP 403 (billing:read/write missing). Worker usage-model GET returned 415; do not infer billing from it. Prior GitHub run 48785916993, job 149986208297, 2026-12-11 12:49 UTC: default_workers_free_confirmed, sameAccount=true. This is historical only; refresh before live inference/deploy. No inference, spend, production mutation or secret disclosure in this audit.

## Cost guard
Official pricing (updated 2026-12-09): https://developers.cloudflare.com/workers-ai/platform/pricing/ — 10,000 free neurons/day; resets 00:00 UTC. Workers Paid bills overage. DeepSeek V4 Pro/V4.1 Flash, Kimi K2.6/K2.7 Code, GLM5.2/5.3/5.3 Flash require paid method or prepaid credits. Exclude these CF routes from free-only execution. Search independent permitted free providers instead.

## Next test gate
1. Refresh same-account billing preflight with authorized existing read-only credential; on failure stop inference. Never activate paid plan or use prepaid balance implicitly.
2. Test GPT-OSS 120B first (open-weight flagship); Qwen3.8 27B, Gemma4 26B and GLM4.7 Flash only as research candidates until relative capability and current family tier confirmed. Do not treat older model as immediate runner-up solely because free.
3. Run a small fixed exact-answer/Italian/coding benchmark, record provider+model ID, response completeness, latency, HTTP status, token/neurons where returned. Keep only top/tier-2 candidates; distinguish catalog presence from successful inference. Compare independent providers without automatic quota circumvention.
4. Review existing `council/workers-ai-binding-20261211` branch before integrating, isolate optional authenticated Cloudflare inference from anonymous catalog; no deploy until fresh plan check and Android/MCP acceptance. Preserve archive and unrelated projects.
