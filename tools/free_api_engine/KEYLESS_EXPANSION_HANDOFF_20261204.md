# Free API Engine — quantity and capability expansion, 2026-12-04

Owner's current priority: discovery of as many no-registration, no-key, no-fee public capabilities as possible across all domains; no pricing, competitor valuation or commercial scoring in this phase. Keep existing publication and rights gates unchanged. Respect access limits; do not bypass authentication or anti-abuse controls. A public endpoint need not be unlimited.

## Evidence at start of cycle
- 35 distinct previously tested endpoint samples; 28 returned data at least once. 5/6 parameterized operations returned data, PyPI package-specific issue corrected but not retested.
- 1,388 unique documentation links previously imported from three sources; 58 additional from BM804 curated and community snapshots, deduplicated against prior links. New total 1,446 document URLs, not independent providers.
- tgeissel/keyless-apis: 78 example endpoints imported with historical third-party evidence; 72 up on 2026-11-02. Do not equate HTTP status with correct data; REST Countries older endpoints are known candidates requiring fresh verification, not approved by old health.
- 56 fixed additional sample operations in expansion_candidates_v1.json. Five unit tests passed; run 47328703823 is authoritative for live results. Distinct from historical probes by sample/operation, not all new providers.

## Expansion families, beyond JSON search
- RSS/Atom: public news, institutional notices, releases, scientific publications.
- CKAN, Socrata, DCAT: data catalog search, tabular query, dataset metadata; public files only.
- SPARQL and public GraphQL: curated read queries, fixed allowlisted public servers, narrow response caps.
- IIIF and OGC: images, museum manifests, map layers, public geospatial data.
- CSV/XML/SDMX/JSONL: economic and scientific time series, public structured datasets.
- Public WebSockets/SSE: discovery only until a bounded read-only test with connection timeout and event count.
- Public compute: translation, QR, chart, avatar and icon generators; verify actual format and content, not HTTP alone.
- Local software functions: Pillow, FFmpeg, Tesseract, Python standard library (hash, text, CSV, compression, time, math), open-source document tools. Local functions are a separate inventory, not external APIs and not deployed by this cycle.
- Public hosted demos: separate experimental category; not a stable backend, do not claim no-cost or keyless production access without verification.

## Other source queues (not imported yet)
https://freeapi.today/
https://restatlas.windseed.app/
https://free-web-services.com/free-apis/no-key/
https://freeapi.watch/no-key/
https://bytetools.bytevancer.com/public-apis
https://free-api.dev/
https://huggingface.co/datasets/SharkSkin/free-apis-for-automators

## Next cycle
Prioritize machine-readable endpoint examples, official API specifications, dedup by provider + method + path template, and use semantically validated sample reads. Keep unknown auth as unknown; public demo key is separate from genuinely no credentials. Distinguish public free access from locally executed functions, no fabricated counts. No bulk download, external AI spend, new accounts, production deployment, or cron in this cycle. Reuse existing adapters when suitable and retain actual errors rather than retrying blocked hosts.
