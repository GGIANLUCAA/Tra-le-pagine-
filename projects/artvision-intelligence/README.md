# ArtVision Social Intelligence V1
Isolated beta; policy.json is the only active experimental configuration. No old renderer, automated publishing, paid calls, remote browser, or modification of main/masters. Owner restrictions always win.

## Workflow
1. Research comparable public videos with authorized access, record URL, date, format, duration, observed metric, same-page baseline and lesson. Include weak examples and avoid survivorship bias. Three is a beta minimum, not a representative sample.
2. Select an authentic artwork; verify current shared registry, Library and queues, aliases and source rights. No repeat as new work.
3. Design a unique brief with emotional premise, first-frame hook, motivated camera keyframes, actual details and smooth ending. No fixed rhythm, clickbait, AI repaint or spoken CTA. Approved Critico identity and Marco Romeo prepared audio only. Cinema has music, no voice. Use approved font; validate actual typography before approval.
4. Preflight requires hash-bound local evidence, rights for source/reproduction/music composition+recording, worldwide commercial Facebook use, approved voice and music platform check. No quarantined tracks. Gate fails closed. It checks evidence structure, not truth of licenses. No network.
5. Render a private candidate from original image, prepared stems and font; H264/AAC 1080x1920, full decode, SHA, cover, report. No claim of aesthetic approval. Independent editorial review binds to actual MP4 and assesses both artistic and social scorecards. No automatic publication.
6. Measure only after separate owner-authorized publishing; compare format, duration and age; retain missing metrics as null, one experimental change at a time, rollback after regressions. Never automatically rewrite policy. No promise of viral success.

## Run
Python 3.10+, Pillow, FFmpeg and ffprobe. Use local/private authorized runner. Input JSON and media must remain private.
```
python -m pip install Pillow
python projects/artvision-intelligence/test_engine.py
python projects/artvision-intelligence/engine.py preflight /private/job.json
python projects/artvision-intelligence/engine.py render /private/job.json --out /private/new-output
python projects/artvision-intelligence/engine.py review /private/new-output /private/review.json
```
job.example.json is a deliberately incomplete template. Copy outside Git and supply real values. The test only checks structural behavior and does not prove a real video. Beta supports Standard only. Museum, live benchmark retrieval, TTS generation, native captions, exact approved cover styling, Library ingestion, Insights collection and mobile/cloud execution are pending integration. Do not call this fully operational until genuine pilot rendered, watched/listened, reviewed and delivered. No new cron or workflows.

Market intelligence is mandatory for real jobs: see market/PROTOCOL.md and market/evidence.json. The preflight rejects missing market snapshot, comparisons and technique evidence. Synthetic smoke only is exempt in its temporary isolated fixture root.
