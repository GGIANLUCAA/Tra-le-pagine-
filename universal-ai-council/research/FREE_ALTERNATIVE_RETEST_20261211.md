# Free alternative retest — 11 Dec 2026
Run: https://github.com/GGIANLUCAA/Tra-le-pagine-/actions/runs/48840352569
Workflow branch: council/free-alternative-retest-20261211; commit 87499dae8624a429f8d36163a4e7f27ca993ce4c.
Actual log: OpenRouter public /models HTTP 200. Exact zero-price IDs from our allowlist: google/gemma-4-26b-a4b-it:free, nvidia/nemotron-3.5-lightning:free. Related current free IDs: nvidia/nemotron-3.5-super-vl:free, nvidia/nemotron-3-ultra-550b-a55b:free, nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free, google/gemma-4-31b-it:free. GPT-OSS 120B/20B, Qwen3.8 27B and DeepSeek exact IDs not present in tested zero-price allowlist; do not assume unavailable globally. Inference did not run: OPENROUTER_API_KEY missing under that secret name. No new spend or generation, no deploy. Free suffix documented: https://openrouter.ai/collections/free-models.
## Independent previous run readbacks
- 48817716662 Google Gemma 4 31B: HTTP 200 STOP 19.441s, output 1200 instead of 1400, hold.
- 48839751251 UplinkSwitch GPT 6.2 Astra UI: HTTP 200, submitted but no verified answer. Hold.
- 48814831862 Workers AI GLM 4.7 Flash: free plan confirmed at time of test, catalog 403, zero inference. Do not retry same scoped token. Direct connector reconnect also failed.
## New alternatives, docs only
- Token Harbor: https://tokenharbor.ai/models/deepseek-v4.1-flash%3Afree, https://tokenharbor.ai/docs/getting-started/quickstart, https://tokenharbor.ai/docs/api/allowance. Exact :free route, free account without card, requires key; check allowance before any call. No account created.
- Munito: https://docs.munito.ai/models/deepseek-ai-deepseek-v4-1-flash-1017 and https://docs.munito.ai/pricing. Free tier documented; verify current quota and strict zero-cost configuration. Do not count Qwen3.8 as independent: https://docs.munito.ai/faq explicitly says Qwen3.8 route serves DeepSeek V4.1 Flash. Check deprecations before promoting.
- Groq: https://console.groq.com/docs/rate-limits lists GPT-OSS 120B/20B and Qwen3.8 free-plan rate limits. Need confirmed free account and permitted credentials before live call.
No modifications to active model catalog. Keep independent provider per exact model and avoid duplicate votes. Handoff intended for all Council research chats; no direct chat delivery confirmed.
