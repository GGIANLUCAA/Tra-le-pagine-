# LLMTR frontier preflight — 2026-12-11
Workflow https://github.com/GGIANLUCAA/Tra-le-pagine-/actions/runs/48878470879, commit bab04020ed1ec8816ca224b25daeba240b5ed2ac. Public GET https://llmtr.com/v1/models HTTP 200, 427 entries, exact IDs below, every reported pricing field zero:
- moonshot/kimi-k3.1-pro-free (prompt, completion, input_cache_read)
- sandbase/deepseek-v4.1-flash-sandbase-free (prompt, completion, input_cache_read)
- nvidia/nemotron-3.5-super-vl-free (prompt, completion)
- qwen/qwen3.8-27b-free (prompt, completion)
Provider docs https://llmtr.com/docs/en/gateway/kimi-k3-1-pro/ and https://llmtr.com/en/models/moonshot/kimi-k3.1-pro-free state Kimi offer ends 2026-12-14 23:59 TRT (21:59 CET), earlier if exhausted. Catalog metadata is not proof of account eligibility or actual inference. No configured key found among COUNCIL_LLMTR_KEY, LLMTR_API_KEY, LLMTR_KEY, LLMTR. No inference, no billing operation, no costs.
Do not enable until an existing authorized credential is available and the exact free model + account entitlement + no-paid-fallback conditions have been verified; fail closed at expiry or provider refusal. No top-up, no subscription. Keep keys server-side; never paste credentials into chat or public code. The optional key-only mode is appropriate. DeepSeek Sandbase is a separately labeled provider variant, not proof of exact DeepSeek V4 Pro. Nemotron and Qwen are potential routes for existing model tiles only if exact identity verified.
Other leads: FreeInference.org official docs https://doc.freeinference.org/models list free models and a key requirement; verify current authenticated catalog and terms, some docs snapshots differ. InferX official pricing and API pages https://www.inferx.net/api indicate some formerly free endpoints moved to paid discounts; do not infer from directory claims. No new account or paid trial initiated.
Production v18 b6f2b5b5-670a-4bf8-9109-07f4897994ab remains active at 100%; no code deploy from this branch.
