# Free API Engine V1 — 4 dicembre 2026

Shared discovery and health inventory for ArtDiscovery, ArtVision, ArtMotion, historical research and future business projects. Recover rather than duplicate:
- docs/CATALOGO_API_PUBBLICHE_V2.md (45 endpoints, historical documentation, PR #37 merged)
- src/rare_research_sources_v3.py (10 adapters, historic test PR #211: 9/10, not current availability)
- src/public_archive_sources_v2.py and src/ai_director_keyless_archives_v1.py (existing archival adapters).

## Current scope
33 curated candidate probes, not 33 certified services. Five discovery directories. Local Markdown importer marks candidates unverified and never fetches discovered URLs. Endpoint IDs, providers and directories are distinct counts. Registry does not contain credentials. Existing adapters are linked by name but not invoked or modified. No media or external AI calls.

## Run
From repository root, Python 3 standard library only:
    python tools/free_api_engine/engine.py --self-test
    python tools/free_api_engine/engine.py --out free-api-report.json
    python tools/free_api_engine/engine.py --probe artic crossref --out free-api-report.json
    python tools/free_api_engine/engine.py --import-readme path/to/public-apis-README.md --out free-api-report.json

Optional Actions workflow: offline test and six small GET probes on this PR, or manual dispatch when available. No cron. No secrets. Reports and actual CI logs are evidence, not the mere existence of a workflow. GitHub minutes may apply.

## Approval rules
- DATA_OK means one HTTP 200 response with a nonempty expected JSON field; does not establish uptime, coverage, commercial rights, quota, or production fitness.
- Record date, HTTP status, latency, schema evidence. No retries on 403/429; no redirects; 10-second timeout, 2 MB response cap, at most ten distinct curated GETs per invocation, sequential with delay. Do not retry blindly across invocations.
- Before adding a new probe, independently verify provider terms, endpoint, request budget and expected response; do not auto-execute URLs from imported lists.
- Unknown terms, rate limits, license or commercial suitability: REVIEW_REQUIRED. Verify each media asset separately.
- Separate truly anonymous APIs from free-registration, limited/noncommercial, deprecated, and paid services. AI Horde/free-tier services require separate treatment, never disguise credentials or evade limits.
- Next: import and deduplicate historical and external catalog candidates; prioritize by concrete use and document quotas; test successive small batches; persistent evidence with freshness/expiry and provider-level budgets; reuse existing adapters for routing only after actual integration tests. Initial goal 500 useful validated endpoints, no arbitrary quota-driven bulk probing.
- No changes to production pipelines, secrets, R2, social, active automations or main without applicable review and authorization.
