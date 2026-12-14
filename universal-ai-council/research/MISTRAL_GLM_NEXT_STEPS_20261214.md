# Council operational status — 14 December 2026

Owner requested one free greeting, Mistral priority, MiniMax only if unavailable, no spending, no publication and no AI menu modification.

## Mistral Large 4
Official free prototype route: https://build.nvidia.com/mistralai/mistral-large-4-1t-a52b and https://docs.api.nvidia.com/nim/docs/product . Existing authorized NVIDIA developer key. Run https://github.com/GGIANLUCAA/Tra-le-pagine-/actions/runs/49337416809 (job 151822933224). Authenticated GET /models HTTP 200 (35 ms) lists exact mistralai/mistral-large-4-1t-a52b and minimaxai/minimax-m3.1-flash. Exactly one POST to https://integrate.api.nvidia.com/v1/chat/completions, prompt `Ciao, come stai?`, max_tokens 1600, stream false. HTTP 200, exact reported model, finish stop, latency 25907 ms, answer `Ciao! Sto bene, grazie. E tu come stai? 😊`. Free developer prototype only. No paid route, purchase or top-up; cost field absent, no billing ledger independently inspected. MiniMax not called because Mistral succeeded. Catalog access is not live inference evidence for MiniMax.

## GLM 5.3 Flash ordinary agent
Existing private lab worker.mjs uses `prompts` allowlist hello/math, checks `Object.hasOwn(prompts,d.question)` in public request and TestBudget, and sends `messages:[{role:'user',content:prompts[d.question]}]`. Thus technically the missing feature is validated arbitrary user `messages`/conversation history rather than a fixed question ID, plus a server-side provider adapter in Council model registry and completion route, authenticated mode, quota and no-paid-fallback checks. No extra NVIDIA model flag can grant production entitlement. NVIDIA prototype already verified online in run 49036046227. Do not remove private-lab guardrails for routine service.

Primary prospective route: BeatAPI `POST https://direct.beatapi.io/v1/chat/completions`, Bearer key stored server-side as proposed `COUNCIL_BEATAPI_KEY`, model `glm-5.3-flash-free`, dynamic messages. Vendor documents zero per-token charge and 1 successful request/min/account before first topup: https://docs.beatapi.io/free-models and https://docs.beatapi.io/api-reference/text-api/glm-chat-completions . No BeatAPI key in earlier secret audit; no BeatAPI binding in current main Worker; no authenticated probe. Verify terms/entitlement for private Council app and exact current free ID before any inference. Never switch to paid model ID or /v1/responses. Respect shared Retry-After.
Alternative: OrcaRouter `POST https://api.orcarouter.ai/v1/chat/completions`, `z-ai/glm-5.3-flash-free`, own authorized key and current free plan: https://www.orcarouter.ai/models/glm-5.3-flash-free and https://www.orcarouter.ai/terms.html . No validated key or response here. Both are provider-documented integration candidates, not independently verified authorization for resale or third-party access.
Official Mistral API lists GLM 5.3 Flash (`zai-glm-5-3-flash`), but Free mode has no API entitlement; https://docs.mistral.ai/resources/release-notes/2026-10-22-zai-glm-5-3-flash-release and https://docs.mistral.ai/admin/billing-usage/usage-limits/ . Do not use paid plan. FreeInference research-only; Puter user-pays and prior catalog GLM full, not proven exact Flash entitlement. AIHubMix coding-glm-5.3-flash-free is coding-specific, not confirmed zero-deposit/general-chat route. Do not use these as automatic production fallbacks.

## Goals
- GLM 5.3 Flash: online private lab works; ordinary agent blocked by missing authorized zero-cost provider entitlement/key and adapter.
- Kimi K3.1 Pro: no stable free inference verified; LLMTR promotion expires 14 Dec 23:59 TRT (21:59 CET) or earlier. https://llmtr.com/docs/en/gateway/kimi-k3-1-pro/ .
- Mistral Large 4: actual free prototype passed, ordinary production entitlement not verified.
- MiniMax M3.1 Flash: 3/3 real free prototype responses verified in follow-up run 49338614310; production entitlement remains unverified.
- DeepSeek V4 Pro: free exact Pro route not verified. Existing V4.1 Flash is distinct.

No new paid spend or publication. Cloudflare read-only verified main production version 0f6f4225-a93f-487b-a24e-01b9021c3234, bindings COUNCIL, COUNCIL_KEY, COUNCIL_OPENROUTER_KEY, VIDEO_LIBRARY. No main Worker or menu change. Only isolated GitHub research workflow and this evidence file added.

## MiniMax M3.1 Flash — follow-up on 14 December
Owner requested 2–3 read-only synthetic test questions, no new spend, no production deployment or AI-menu changes. Official NVIDIA model page https://build.nvidia.com/minimaxai/minimax-m3.1-flash confirms a free prototype endpoint, distinct from paid partner endpoints. Isolated run https://github.com/GGIANLUCAA/Tra-le-pagine-/actions/runs/49338614310 uses the existing NVIDIA key, exact `minimaxai/minimax-m3.1-flash`, GET `/v1/models` then at most three POSTs to `https://integrate.api.nvidia.com/v1/chat/completions`, no tools or retries; stops on missing credentials, unexpected identity/cost, incomplete response, provider error or Retry-After. Run completed successfully; final evidence below supersedes the pending checkpoint. Cloudflare read-only recheck confirmed main Council unchanged, version 0f6f4225-a93f-487b-a24e-01b9021c3234, 100% traffic. No purchase, top-up or paid route initiated.

**Kimi expiry gate:** LLMTR official documentation https://llmtr.com/docs/en/gateway/kimi-k3-1-pro/ confirms `moonshot/kimi-k3.1-pro-free` expires on 14 December 2026 at 23:59 TRT = 21:59 CET (Italy), or earlier if capacity runs out. After retirement, HTTP 410 `model_retired`, no suggested replacement. Treat as a temporary route, never auto-switch to a paid model, buy credits or top up. GLM ordinary agent and exact DeepSeek V4 Pro zero-cost provider verification remain outstanding.

### MiniMax final verified results
Run 49338614310, job 151827283360, completed 14 December 2026 at 16:45:14 UTC (17:45 CET). Catalog HTTP 200 in 145 ms, exact model authorized. All three POSTs HTTP 200, exact reported model `minimaxai/minimax-m3.1-flash`, finish `stop`, no retry or error.

| Test | Response | HTTP | Latency | Tokens input/output |
|---|---|---:|---:|---:|
| Ciao, come stai? | Ciao! Sto bene, grazie 😊 E tu, come stai? Come posso aiutarti oggi? | 200 | 26.019 s | 185/144 |
| Calcola 83 x 17 - 49. Rispondi soltanto con il numero. | 1362 (correct) | 200 | 14.662 s | 198/27 |
| Spiega in italiano, in due brevi frasi, la differenza tra un modello AI e una API. | Un modello AI è l’algoritmo allenato che genera previsioni o risposte a partire dai dati. Un’API è l’interfaccia standardizzata che permette a un’applicazione di inviare richieste e ricevere i risultati dal modello o da altri servizi. | 200 | 19.130 s | 202/230 |

3/3 passed. Mean request latency 19.937 s. Total reported tokens: 585 input, 401 output. Expected new charge EUR 0.00 under documented free developer prototype endpoint; actual charged amount cannot be independently certified because `usage.cost` absent in all responses and billing ledger not queried. No paid endpoints, purchases, top-ups, or deployment. MiniMax is validated for prototyping, not automatically authorized as an ordinary production agent. No further inference needed in this cycle. Kimi expiry constraint remains as above.
