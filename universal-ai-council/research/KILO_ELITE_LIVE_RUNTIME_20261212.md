# Council live runtime evidence — 12 December 2026

Production v23 verified 100% via Cloudflare, version 67e0a83d-e4d0-45e9-acf1-91cf38f666f2, deployed 18:12 UTC. Source d370ec507de0c7759db1676ac86ed2fdc7cdfbf1, release run 49008411518: 61/61 unit tests, Android emulation, public readback, preserved storage namespace and OpenRouter binding. Authenticated production catalog not checked (no login fixture). Configured 15 anonymous models, 16 distinct given OpenRouter configured and no Workers AI binding. Availability fluctuates.

## Real runtime test
Run https://github.com/GGIANLUCAA/Tra-le-pagine-/actions/runs/49015782386, job 150765437648. Actual deployed source built locally; Council class and in-memory SQLite, not a mock provider and not authenticated production. Two sequential anonymous Kilo probes, no key, no retries, exact free model IDs and current zero pricing verified by runtime before POST. Synthetic prompt: 83 × 17 − 49, answer only numeric result. Both GET and both POST HTTP 200, no Retry-After. Exact model, stop and reported cost 0 confirmed by Council.
- Nemotron Ultra 550B: 1362, 6545 ms, pass.
- Flint V1.1: 1362, 23971 ms, pass.
These are two real successful calls and one simple task each, not general intelligence, sustained availability, or a full multi-agent round test. No production modification or paid inference in this cycle. Prior draft #448 is superseded for production integration by v23; avoid duplicate implementation.

## Next priority: frontier options
- Puter isolated lab v2 https://council-puter-lab.600led.workers.dev already published, run 48996492627. QA passed but real inference not tested; requires owner's own authorized Puter sign-in, verified free allowance and exact zero price. Kimi K3.1 Pro and GLM 5.3 are first candidates. Never share credentials in public repo.
- NVIDIA NIM official model pages advertise free developer/prototyping endpoints: https://build.nvidia.com/moonshotai/kimi-k3_1-pro/build ; https://build.nvidia.com/z-ai/glm-5-3/build ; https://build.nvidia.com/deepseek-ai/deepseek-v4.1-flash/build ; terms https://docs.api.nvidia.com/nim/docs/product . Requires NVIDIA API key, confirm actual current availability/deprecation, free entitlement, terms permit intended use and no paid billing before calls. Keep optional authenticated mode only. No account or key verified here.
- Infron direct GLM 5.3 free listing https://app.infron.ai/models/z-ai/glm-5.3%3Afree states $5 retained balance required and ending December 15 2026. Do not top up or prioritize a temporary offer. Kimi free route https://models.infron.ai/models/moonshotai/kimi-k3.1-pro%3Afree likewise needs current terms check. Do not infer direct entitlement from Puter catalog.
- Numes https://numes.ai/models current rates show DeepSeek V4.1 Flash free, Kimi K3.1 Pro and GLM 5.3 paid; free alternative only for DeepSeek subject to current conditions. No real calls yet.

Continue with verified zero-cost options, exact top/runner-up model identity, one logical tile per model, no quota evasion, no spurious success. Need authenticated production multi-agent acceptance on Android; preserve history and avoid deploy from stale branch.
