# Quality-first Council — 2026-12-11

Owner directive: at most two models per family; prioritize intelligence and distinct approaches. No new accounts, no paid inference, no Work credits. No production changes.

## Verified evidence
- Text benchmark 48766971223: 14 model candidates, 12 answered, 10 passed all 6 objective checks. Full text/translation/summaries in quality-and-capabilities-20261211.json. Single synthetic exercise, not general intelligence ranking.
- Capability run 48767188007: 3/3 synthetic vision tests (DeepSeek V4.1 Flash, Qwen3.8 27B, Qwen3.5 397B); 3/3 synthetic function-call tests (GPT-OSS 120B, Gemma4 26B, Laguna XS). No external tool executed.
- Curated catalog implementation: 85fb726e6561b9423e3ee7480d0b90325df914db and 7ce6dab82a8d9be175976b8979d6ae4dcc814f75. Eleven selectable entries across ten families (two GPT-OSS variants only), Kilo opt-in experimental only. Legacy models hidden but old history preserved. Replaced retiring Llama 70B as default synthesis.
- Integration live run 48767514052: static checks passed, two models answered, Qwen3.8 HTTP 400, summary HTTP 429; **not a passing live end-to-end run**. Do not retry a rate-limited endpoint repeatedly.
- Rate-limit fix: 1ba27a14cecd7878d76e67cd998b6e65124460bf. Offline regression run 48767814033: five tests passed, including mocked rate-limit fallback to a distinct provider with no same-provider retry and no Kilo if not selected. This verifies logic, not live inference availability.
- Further candidate run 48767930543: Flint 1.1 and Gemma 4 31B Kilo, plus Unclose with documented public placeholder, pending at handoff creation. Do not promote until results are reviewed.
- No deploy or merge into the Work branch.

## Sources and exclusions
- https://github.com/mnfst/awesome-free-llm-apis
- https://github.com/surendranb/free-inference
- https://github.com/diegosouzapw/OmniRoute
- https://github.com/PythonOtakus/FreeLLMAPI
- https://github.com/last-million/free-llm-hub (license notice in current README: noncommercial; do not copy code into commercial app without verifying license)
- https://www.ovhcloud.com/en/public-cloud/ai-endpoints/catalog/ (no-account trials; paid rates exist with keys, availability changes)
- https://kilo.ai/docs/gateway/models-and-providers (free trial, data may train upstream; avoid sensitive/production workloads)
- https://www.uncloseai.com/python-examples.html (public placeholder choose-any-value, prior no-header catalog 401; both hostnames same actual Qwen model, not separate AI)
- https://www.uncloseai.com/terms-of-use.html (no excessive requests, attribution for competing services, no SLA)
- https://huggingface.co/docs/hub/spaces-api-endpoints (public Gradio API access with quotas; individual app permission needed)
- https://www.reddit.com/r/LLMDevs/comments/1ygpqgo/checked_7_free_llm_api_tiers_against_the_lists_0/ (anecdotal, inconsistent OVH anonymous quotas; live 429 observed here)
- https://github.com/Feng-H/pi-opencode-zen (older keyless flow stopped in September; official docs require login/key)
- https://vercel.com/changelog/flint-v1-1-now-available-on-ai-gateway-for-free (Flint coding model, not proof of no-key Vercel access)
- Exclude opaque auto routers/stealth aliases from unique model counts, duplicate quantizations, sub-3B models with poor Italian, retired Llama/Qwen routes, unauthorized web-chat scraping, account-required providers from anonymous catalog.

## Next acceptance
Review Kilo terms and add explicit opt-in disclosure before using its routes outside synthetic testing. Verify actual Android PWA and Cloudflare deployment. Re-run a bounded live Council test when provider quota is naturally available; report failures honestly. Vision/tool tests verify individual APIs, not integration into the site. Further quality tests should use independent harder tasks (coding bug fix, multi-step logic, summarization factual fidelity), not only simple questions. Prefer full-precision quality evidence over parameter count. No production deployment until gates pass.
