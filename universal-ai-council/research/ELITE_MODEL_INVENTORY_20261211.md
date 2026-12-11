# Council Elite inventory — 2026-12-11

15 selectable models in experimental code, including 3 conditional entries. Not a production deployment. 46/46 offline regression tests: run 48817899995.

## Real evidence
- Nemotron Ultra: 4/4 semantic answers, English keys instead of requested Italian; strict schema failed. Zero reported cost, 22.508s. Run 48816270016.
- Flint: one correct arithmetic answer, zero reported cost. Run 48811152364.
- Gemma 4 31B direct Google: HTTP 200, 19.441s, incorrect 1200 instead of 1400. Hold quality. Run 48817716662.
- Earlier benchmark: Nemotron Lightning 5/5, Mistral Small 2/5, Apertus invalid JSON (semantic score unknown). Run 48774349040. Different prompts, not a comparable ranking.
- Qwen4 35B, Apertus, Reflection Beam: real arithmetic responses. Run 48776205306.

## Retain and test
Nemotron Ultra, DeepSeek V4.1 Flash, GPT-OSS 120B, Qwen4 35B, Nemotron Super VL, Reflection Beam, Muse Ember, Flint, GLM 4.7 Flash, Gemma 4 26B. Remaining active reserves: Qwen3.8 27B, GPT-OSS 20B, Laguna XS, Apertus 8B, Olala Mini (candidate for removal).

## Next
Prioritize Qwen Max, DeepSeek Pro, Kimi Pro, GLM Max and MiMo Pro; exact current model IDs, pricing and authorized routes must be verified before inference. No paid fallback, no quota evasion. Benchmark identical questions across candidates; separate format, accuracy, availability, latency, cost and model identity. Preserve historical IDs. Do not remove or deploy models on this inventory alone.
