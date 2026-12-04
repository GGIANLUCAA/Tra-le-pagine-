# Universal API Engine — Discovery and competition audit (2026-12-04)

## Actual baseline
PR #425, run 47325735782, job 145016324196: 6 offline tests passed; 4/6 anonymous probes returned expected nonempty JSON: PyPI 43 ms, World Bank 195 ms, Art Institute Chicago 424 ms, Crossref 2914 ms. Met returned 410; Europe PMC network error. These are point-in-time tests, not rights clearance or uptime guarantees.

## Measured directory inventory
Fetched three public README snapshots through authorized GitHub connector, filtered tables for Auth No, HTTPS Yes and actual https:// documentation URL. Deduplicated by documentation URL (www prefix, trailing slash and fragment normalized). Not service/provider identity deduplication. No arbitrary endpoint requests. Source snapshot details:
- public-apis/public-apis | blob d8c42275f7526862c3b4fa961ab4fba05ae1edf2 | matching rows 1182 | new URLs 1179
- public-api-lists/public-api-lists | blob 8a5decf75743ead6198f3e131dd19cb92b93be0e | matching rows 347 | new URLs 182
- alexandresanlim/public-apis-no-auth-only | blob 1c588fde0b77b251603efe80dac04f7fa0785308 | matching rows 582 | new URLs 27
Distinct documentation URLs: 1388. Distinct host strings: 1231. Categories (directory labels, first occurrence):
- Development: 161
- Government: 106
- Games & Comics: 86
- Open Data: 80
- Geocoding: 65
- Cryptocurrency: 64
- Finance: 62
- Science & Math: 59
- Transportation: 48
- Health: 41
- Video: 37
- Test Data: 36
- Sports & Fitness: 33
- Security: 32
- Books: 28
- Personality: 26
- Animals: 25
- Art & Design: 23
- Business: 23
- Currency Exchange: 23
- Environment: 23
- Jobs: 22
- Weather: 22
- Calendar: 21
- Food & Drink: 20
- Music: 19
- Entertainment: 18
- Email: 17
- Anime: 16
- Machine Learning: 15
- Shopping: 14
- Social: 13
- Vehicle: 13
- URL Shorteners: 11
- Blockchain: 10
- Photography: 10
- Open Source Projects: 9
- Cloud Storage & File Sharing: 8
- Documents & Productivity: 8
- Data Validation: 7
- Dictionaries: 7
- News: 7
- Events: 4
- Anti-Malware: 3
- Text Analysis: 3
- Patent: 2
- Phone: 2
- Programming: 2
- Tracking: 2
- Education: 2

## Evidence and build vs reuse
- https://www.freepublicapis.com/api : anonymous directory JSON, published 1000 requests/day; test response with limit=10 had records with null health and some authenticated services; do not treat directory inclusion as keyless confirmation. Verify directory reuse policy before commercial ingestion.
- https://github.com/jentic/jentic-public-apis : CC0 specifications, OpenAPI/Arazzo. Catalog counts do not equal anonymous API counts.
- https://github.com/jentic/jentic-one : Apache-2.0 execution layer, beta; pin version, inspect NOTICE, security, tenancy and operational overhead before adopting.
- https://github.com/APIs-guru/openapi-directory : machine-readable specs; inspect per-source origin/license. Do not equate public specs with free access.
- https://upapi.io/marketplace : commercial benchmark, unified key/request shape and MCP.
- https://registry.modelcontextprotocol.io/ : discovery only, not a trusted execution allowlist.
- https://openrouter.ai/collections/free-models/ : free model router requires account/key; respect rate limits and data terms; use only for ambiguous classification, not basic parsing or rights decisions.

## Roadmap and gates
1. Ingest licensed directory snapshots, deduplicate provider/operation/version and retain source attribution. Do not silently drop non-CORS APIs (server-side use).
2. Parse OpenAPI global and operation security (operation overrides, empty security, optional alternatives); resolve local refs safely; no remote refs or arbitrary request execution by default. Spec is not proof of no-auth or free use.
3. Prioritize commercially useful GET operations; require official docs, known auth, quotas, terms, response schema, data license, commercial/proxy/redistribution suitability and known unit cost. Unknown => internal review or blocked, not sold.
4. Controlled probes by provider, small batch, cache, respect Retry-After, no repeated 403/410, HTTPS host allowlist, private-IP/redirect/SSRF protections, response size caps; separate transport/data/quality/rights states. Measure multiple dates before reliability claims.
5. Benchmark native adapters against Jentic/Arazzo in sandbox, choose minimal operational dependency. Provide typed search/execute endpoints and MCP with caller isolation, explicit allowlists and budgets. Never expose existing private credentials to external clients.
6. Start with 50 high-utility approved operations across research, media, open data, business and developer tools; scale only with demand and reliability. Build workflows (not just commodity API proxy).
7. Existing authorized credits: use free search/inference first; model calls only when deterministic parsing cannot solve ambiguity. No new spend or subscription, no commercial credential sharing, no unbounded bulk calls. Actual external paid inference not executed in this audit.
8. Keep branch isolated; no merge, deployment, cron, publication, customer onboarding or runtime integration in this audit.
