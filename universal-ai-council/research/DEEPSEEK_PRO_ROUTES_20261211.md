# DeepSeek Pro — route register 2026-12-11

Target: DeepSeek-V4-Pro-0813, API alias deepseek-v4-pro on official API, not Flash or distilled variants. Official model and mode: https://api-docs.deepseek.com/quick_start/pricing/ and https://api-docs.deepseek.com/news/news260813/. Expert Mode was announced for web/app; current UI and exact served version need an interactive check. Official API is metered.

| Route | Evidence | Status |
|---|---|---|
| Official chat https://chat.deepseek.com | Expert Mode official release | Manual free chat candidate, not API |
| ModelScope https://api-inference.modelscope.cn/v1/models | Direct public catalog retrieved 11 Dec; exact deepseek-ai/DeepSeek-V4-Pro-0813 present | HOLD authentication, exact quota and permitted use |
| Tencent https://cloud.tencent.cn/act/pro/tokenplan | Official catalog plus developer community reports 1M promotional tokens for original V4 Pro https://developer.cloud.tencent.com/article/2799637 | HOLD account eligibility, exact ID, hard spend stop |
| Alibaba https://help.aliyun.com/zh/model-studio/model-pricing | Exact 0813 listed; paid in Frankfurt; Chinese regional promotional quota reported https://www.cnesa.cn/13069.html | HOLD regional eligibility and current free quota |
| Baidu https://intl.cloud.baidu.com/en/doc/qianfan/s/7m95lyy43-intl-en | Exact ID documented | HOLD: promotional credits for older DeepSeek versions do not establish Pro free quota |
| OpenRouter https://openrouter.ai/deepseek/deepseek-v4-pro-0813 | Exact model listed with nonzero prices | HOLD paid, no request |
| UnoRouter | Previous HTTP 429 on Step 5, not Pro | HOLD exact Pro and quota; do not repeat rate-limited test |
| Puter | User-associated quota | HOLD exact model and entitlement |
| Intern InkStone https://discovery.intern-ai.org.cn | Monthly research credits reported; exact Pro unverified | HOLD terms and eligibility |
| Indian developer community https://www.reddit.com/r/IndianDevelopers/comments/1xotl0c/were_giving_free_deepseekh/ | Community report of free inference with data-use tradeoff; exact version not established | Discovery only; no private inputs |
| Rate Cloud https://www.reddit.com/r/AiBuilders/comments/1y56axq/we_opened_3_hours_of_free_api_access_to_glm/ | 25 Nov three-hour promotion | Expiry and exact version unverified |
| NVIDIA NIM | Earlier availability/discontinuation reports | HOLD current model availability |

Community discovery sources: https://github.com/peter123023/awesome-free-llm-api (10 Dec), https://github.com/surendranb/free-inference. Some claims conflict with official DeepSeek continued Pro service; prefer official documentation. Catalog presence is not inference or proof of free quota. ModelScope noncommercial use restriction reported by community: confirm official terms before use.

## Acceptance test
1. Public catalog exact ID, current terms, authentication and hard zero-cost gate (no paid fallback).
2. Three separate benign prompts: A) 6800 - 4800 - 350 - 250 (1400); B) median of 18,2,11,7,9 (9); C) simple interest 8000 at 3% for 9 months (180). Check actual output, declared model identity, latency, usage and quota.
3. Test reasoning/coding with synthetic nonprivate inputs; require repeated success before candidate promotion. Provider metadata is not independent proof of weights.
4. Classify 401/403 as credential/eligibility, 429 as quota/rate-limit, DNS/transport as network issue. Respect Retry-After and provider terms. No key rotation to evade quotas.
5. Prefer existing authorized GitHub runner when direct environment has no network; Cloudflare only after scoped deployment and quota verification. Keep existing routes. No production changes.

This update records research and a verified public catalog only. No new authenticated inference, no spending, no deployment.
