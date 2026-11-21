# ArtVision V346 · Voice prosody evidence — research, NOT an approved replacement

**Date 2026-11-21.** Owner asked for an evidence-based comparison of natural breaths, pacing, pauses and Italian vocal expressiveness in previously produced Critico d'Arte audio, particularly Google Gacrux versus ElevenLabs Marco Romeo. The original recordings were inspected in the conversation container; this GitHub file persists the measured evidence and warns against spending credits for random retries. **This is RESEARCH ONLY; it does not change V345 approved series voice, settings, or production automation.**

## Source files and measured results

| Actual voice-only source | Duration | Script words | Gross WPM | Near-silent intervals >=0.5s | Approx. F0 10th–90th range |
|---|---:|---:|---:|---:|---:|
| Google Gacrux — Hugo Simberg *The Garden of Death* V146 original WAV | 109.36s | 230 | **126.2** | 26 | 11.7 semitones |
| ElevenLabs Marco Romeo — Cot *The Storm* V343 original MP3 | 122.83s | 299 | 146.1 | 5 | 13.9 semitones |
| ElevenLabs Marco Romeo — Cot V344 original MP3 | 39.47s | 114 | **173.4** | 2 | 14.2 semitones |
| ElevenLabs Marco Romeo — Cot V345 expressive MP3 | 39.89s | 114 | **171.7** | 2 | 13.4 semitones |

**Method:** FFmpeg decode to 16k PCM; words counted from the exact recorded scripts. Quiet intervals by adaptive RMS in 30ms windows with per-track threshold 10% of p90 RMS (min 0.0015), interior segments only, >=500ms. F0 tracked with Parselmouth. These are descriptive measurements, **NOT measured breathing or subjective voice rankings**. Different Google/Eleven scripts prevent a controlled provider comparison. The two Eleven V344/V345 recordings are **the same 114 spoken words**.

### Most important controlled finding (same script, same voice)

The V345 rerender added three emotional direction tags and set stability 0.4, similarity 0.75. Total voice duration increased only **0.42 seconds** compared with V344. Last 20-word paragraph:
- V344: ~6.20 s (~194 WPM)
- V345: ~6.09 s (~197 WPM), **despite** inline `[slower, softer, thoughtful]`.
Therefore the chosen V345 tags did NOT actually slow the ending. Adding more emotion/pitch is not a fix for timing; the speech timing must be directed and verified. Alignment paragraph gaps in V344 are ~0.04–0.24s; V345 ~0.04–0.35s. Historical Gacrux ASR sentence boundaries often suggest ~0.7–1.3s, although ASR timestamps are less precise.

## Technical research checked against official provider documentation
- Eleven v4 **does not support SSML `<break .../>`**. Appropriate punctuation and sparse voice audio tags `[pause]`, `[short pause]`, `[long pause]`, `[thoughtful]` are recommended by https://elevenlabs.io/docs/overview/capabilities/text-to-speech/best-practices and https://elevenlabs.io/it/blog/how-to-add-pauses-in-ai-voiceover .
- `Multilingual v2` has exact SSML breaks and is described as stable for long narration; it has **not yet been tested on identical Italian ArtVision text**; superiority is NOT verified.
- Separate official ElevenLabs docs differ about the `speed` setting for v4 and Agents. Do not depend on an unsupported setting until validated in the exact TTS endpoint; do not assume parameter changes work just because the API accepted them.
- Breath sound count cannot reliably be inferred from RMS silence; don't add fake breaths or claim a human sound without a separate auditory QA.
- Short social video naturalness may improve with a **shorter script** (e.g., ~90–100 words instead of the rushed 114 words for a ~45s video), not by forcing the same 114 words into 39s. Every artwork gets its OWN organic duration.

## Controlled next experiment, NOT automatically authorized
First audition the existing normalised samples made for owner:
1. Google original 26s vs Marco long 26s (**different scripts**, comparative listening only).
2. **V344 vs V345 identical text**: judge whether the V345 emotion tags genuinely improve the voice.
3. **V345 original vs a zero-TTS edit with +2.84s pauses between meaningful paragraph boundaries**: this tests pacing only, does **not** add natural breath sounds nor provide new TTS.

Only if owner hears a useful improvement, authorize **at most one small same-script paid A/B**:
- v4 Marco with sparse documented pause tags + natural punctuation and a concise conclusion
- Multilingual v2 Marco with two/three SSML break points
- Leo voice only when owner selected and voice ID verified, as a separate parameter test

Hold everything else constant and read actual account credit usage **after delayed billing** before comparing. Never create four paid variations just to hunt for a perfect result. On-device blind scoring by owner: naturalness of Italian, pauses, breaths, semantic emphasis, spoken ending (1–5). No platform-wide or personal superiority inference from different scripts.

**Status:** evidence collected, audio samples and full report created physically in current conversation; not uploaded as audio to GitHub; **0 new ElevenLabs credits during this analysis**. ElevenLabs remains owner's present voice for new Critico videos under V345 until further explicit decision. Historical Google Gacrux is an important artistic benchmark, NOT an automatically selected fallback.
