# START HERE — ArtDiscovery V2 (03/12/2026)

Owner goal: independent high-quality artistic image discovery, multi-tag genres (surreal, absurd, children, women, older people, etc.), beauty first; independently predict social appeal and learn only from verified data. Do not disturb current video and frame-extraction engines.

V1 verified: [run 47079410273](https://github.com/GGIANLUCAA/Tra-le-pagine-/actions/runs/47079410273), 34 unique records, 7 actual visual analyses, 9 reference-only, 5 offline tests passed. No persistent photos in V1.

V2 branch: artdiscovery/v2-archive-20261203. New archive_v2.py: three museum adapters, persistent SQLite records, balanced categories/sources, LAION linear B32 aesthetic score and CLIP, optional private JPEG previews, per-category rankings, hash/near-duplicate detection. Uncalibrated scores are not empirical predictions. V2 validation is separate: inspect Actions and logs before claiming success.

## Verified checkpoint — 03/12/2026

- [Final validation run 47143053820](https://github.com/GGIANLUCAA/Tra-le-pagine-/actions/runs/47143053820): 28 tests passed. Seven sources returned 1,269 unique records, including 837 reference-only. The runner verified 148 JPEGs from 150 image attempts, with 39,773,359 source bytes and 634.21 seconds elapsed. Cleveland yielded 77 images, Met 61 and Commons 10. Chicago's image host was paused after two errors. The 100-image gate passed. The previous [run 47136439630](https://github.com/GGIANLUCAA/Tra-le-pagine-/actions/runs/47136439630) remains the reference for the 117-image ranking replay.
- The V&A adapter was tested on two live API pages with eight distinct reference records. The current branch has seven source adapters. Openverse, Library of Congress and V&A provide references for later asset-rights verification.
- Replayed genre rankings against the 117 verified records. A shared top portrait was repeatedly misclassified. Editorial ranks now use agreement between retrieval and CLIP tags. Keep the exploratory candidates. The final validation returned five ranked absurd candidates, 23 children, 27 women and 19 older people. The surreal group still had too little concordant evidence for the weighted rank. Current labels remain provisional.
- The private mobile gallery was tested at 360 CSS pixels with 15 independently fetched and hash-matched artwork images. The site build includes only byte-exact previews with explicit editorial and rights evidence. No protected public deployment was verified. The private gallery build and dry-run report are available on every persistent cycle.
- Read-only social benchmark: 25 historical Instagram reels with reported plays and 12 Facebook reel observations without comparable play counts in this export. The current owner allowlist has zero eligible entries. Keep the legacy exclusion. Image analysis and benchmark evidence do not provide a prediction of reach.
- The R2 dry run planned 100 previews / 18,069,846 bytes and made no network writes. Cloudflare readback confirms the candidate bucket has no public domains and the ArtDiscovery prefix is empty. Remaining monthly storage headroom is unverified. Keep live transfers gated on verified scoped credentials and budget. A protected site route and durable production runner are still pending.
- [1,000-image benchmark run 47138941690](https://github.com/GGIANLUCAA/Tra-le-pagine-/actions/runs/47138941690) passed with 1,060 distinct verified JPEG previews and SHA-256 receipts across six SQLite reopen cycles. It took 1,400.15 seconds, downloaded 385,775,228 source bytes, and generated 203,308,467 preview bytes on the isolated runner. Wikimedia rate limits caused per-cycle cooldowns while Cleveland continued. The retained artifact contains checksums and cycle receipts. Its ZIP SHA-256 is `9612f4189a7d60778ac6bf927e69af59016d62ee579dcc351dd5c104e9e753e5`. The existing hourly development supervisor completed its first checkpoint review. Live ingestion still needs a durable production runner and authorized storage.

## Resume in Work
Read AGENTS.md, START_HERE_GPT.md and docs/REGOLE_ATTIVE.md from current main, then this branch's tools/artdiscovery/README.md and HANDOFF.md. Check latest V2 run; fix failing stages and verify actual outputs before extending. Preserve branch isolation and all existing production. No new spend, paid services, publication, or recurring runner without verification of authorization/resources. Public repository must not contain private media or credentials.

Next milestones, in order:
1. Validate V2 model score and source errors; benchmark on a small stratified set with visual QA, compare expert/human judgment, rank within genres rather than globally only.
2. Expand adapters incrementally from three to 20 where official access permits; keep discovery metadata separate from acquisition permissions. Add persistent query cursor, bounded retries/backoff and fair budgets. Test 100 then 1000 actual images, record throughput/bytes, no claim of completion from record count.
3. Choose private durable storage (existing authorized Cloudflare R2 only after checking namespace, quotas and credentials), import previews with readback SHA, dedup across cycles and rights/retention handling. Generate read-only gallery of permitted images, filter by tag, aesthetic score, source and approval, mobile QA; don't expose private media.
4. Social read-only: analyze permitted competitor data and own Meta metrics; comply with legacy-exclusion allowlist of 30/11, distinguish hypothesis from evidence; no invented metrics or claims. Add static/reel/platform split, reach-normalized engagement, exploration, validation.
5. Set isolated recurrent execution only after resource/permissions checks; no duplicate automations; report discovered, visually analyzed, actually stored/readable, errors and costs separately. Do not publish without explicit authorization and gates.

Run locally in private directory with Python 3.11 and torch, pillow, transformers 4.x:
```sh
python -m unittest discover -s tools/artdiscovery -p 'test_*.py'
python tools/artdiscovery/archive_v2.py --db /tmp/artdiscovery/catalog.db --out /tmp/artdiscovery/report.json --preview-dir /tmp/artdiscovery/previews --genres surreale assurdo bambini donne anziani --vision --max-images 12
```
Never interpret LAION/CLIP scores as proof of viral success. Explicitly document limitations. Continue from verified checkpoints, not from scratch.

## Storage safeguard — 03/12/2026

Account inventory observed in read-only Cloudflare listing: 4 buckets, 9,445 objects, 20,877,497,843 bytes; dashboard owner screenshots show R2 Paid, Workers Free, 6.57 GB-months accrued and $0.00 usage at observation. The invoice endpoint remains unavailable. Do not equate occupied bytes with GB-months. Added storage_budget.py; live transfer and run_cycle require a complete account inventory snapshot observed within one hour (observed_at ISO timezone, inventory_complete=true, account_bytes integer, artdiscovery_bytes integer). Pilot planning cap 1 GB ArtDiscovery, warn at 50 GB account, review at 80 GB, hold at 100 GB; review/hold block ArtDiscovery uploads only. These are conservative proposed pilot guardrails, not a Cloudflare spending limit or authorization to incur new costs. Continue discovery/dry-run and do not delete files. Obtain fresh verified inventory, scoped credentials, explicit storage/cost approval before apply. Tests added in test_storage_budget.py; verify latest CI before claiming passed. No live transfer or cloud settings changed.
