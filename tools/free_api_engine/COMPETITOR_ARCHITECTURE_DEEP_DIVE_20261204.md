# Competitor architecture deep dive — 2026-12-04
## Verified primary references
- Jentic: https://docs.jentic.com/ ; https://github.com/jentic/jentic-public-apis ; https://github.com/jentic/jentic-one ; https://github.com/jentic/jentic-api-scorecard . Public docs advertise 10,000+ APIs; GitHub organization has older/lower spec counts, so avoid treating headline counts as measured inventory. CC0 spec repository; Apache-2.0 execution and scorecard projects. Beta execution broker separates discovery, authorization, encrypted credentials and auditing. Arazzo describes workflows; not proof of free access.
- Pipedream: https://pipedream.com/apps (3,219 apps, 15,039 tools reported); https://pipedream.com/connect (per-user credentials injected through proxy); https://github.com/PipedreamHQ/pipedream/blob/master/LICENSE (source-available; do not copy commercially without license review).
- Composio: https://github.com/composiohq/composio ; https://docs.composio.dev/docs/authentication ; 1,000+ toolkits, session/user auth. Credentials and service accounts still needed.
- RapidAPI: https://docs.rapidapi.com/docs/what-is-rapidapi ; independent API sellers, unified marketplace key, provider-specific plans.
- upAPI: https://upapi.io/docs ; https://upapi.io/pricing ; 129 operations reported, $0/1k, $29/100k, $99/500k, $499/5m weighted monthly units. Heavy operations consume 2–25 units; direct reads usually one. Own workers, public data, some browser/proxy/compute operations, and pooled quota. Not evidence of upstream redistribution rights or profitability.
- ApyHub: https://apyhub.com/pricing ; $0/3k, $16/100k, $42/500k atoms per month on displayed plans. Atom != request; provider model and first-party utilities.
- APIs.guru: https://github.com/APIs-guru/openapi-directory ; https://api.apis.guru/v2/list.json ; weekly updates, CC0 contributed definitions; public means accessible after defined steps, not necessarily anonymous or free.
- https://spec.openapis.org/oas/v3.0 ; operation security overrides root; empty array or empty requirement can declare anonymous/optional access; missing security should remain conservative unknown until checked.
- https://github.com/OpenAPITools/openapi-generator ; generated clients from reviewed specs only, sandbox untrusted inputs.
- https://docs.airbyte.com/platform/connector-development/connector-builder-ui/overview ; reusable declarative connector patterns, license per component.
- https://github.com/gotenberg/gotenberg ; https://github.com/LibreTranslate/LibreTranslate ; https://github.com/searxng/searxng . Self-hosted utility candidates, hosting cost and dependency/data licenses separate. AGPL obligations for LibreTranslate/SearXNG; respect upstream search terms, no public-instance abuse.

## Recommended product architecture
1. Keep anonymous sources (no user action), internal authorized free-tier keys, customer-owned keys, paid/licensed upstreams and self-hosted utilities separate. No sharing existing project credentials with third parties.
2. Discovery import and dedup by provider/API/version/method/path. Generate candidate definitions from reviewed OpenAPI, no automatic requests against imported hosts.
3. Gate by actual response, semantics, quotas, commercial/proxy rights, freshness, privacy and allowed purpose. Publish only verified operations. Per-provider shared budgets, cache with permitted TTL, circuit breakers, allowlist, SSRF protections, tenant isolation.
4. Typed execution interface and MCP; search by intent. Use deterministic parsing and cheap matching before LLMs. Workflow orchestration creates product value beyond public data.
5. First launch focus: research and open data, media metadata, document utilities, development data; no claim to unrestricted scraping, proprietary datasets, private social data, or universal LLM generation.
6. Reuse Jentic spec/scorecard, benchmark Jentic One in sandbox against existing lightweight runner; choose minimal deployment. Do not copy restricted components or blindly trust third-party specs.
7. Price by cost weights only after measuring marginal compute, upstream limits, cache hit rates and demand; neither benchmark implies profit.
8. Keep independent PR #425; no new paid calls, subscriptions, deployment or cron. Existing evidence 1,388 discovery links, 28/35 baseline endpoints returned data at least once, 5/6 parameterized operations returned data; not commercial clearance.
## New pilot
tools/free_api_engine/openapi_discovery.py and workflow free-api-openapi-discovery-v1.yml. Seven unit tests passed on first run 47327896899; directory JSON exceeded 8 MB cap. A controlled correction raises the cap to 40 MB solely for the fixed index, individual specs remain 8 MB. Run 47327988733 pending at writing; no upstream operation execution. Record actual outcome after logs. 
