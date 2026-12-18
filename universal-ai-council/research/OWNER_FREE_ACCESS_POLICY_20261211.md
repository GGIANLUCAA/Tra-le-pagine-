# Owner policy — anonymous-first, zero-cost inference
Confirmed by Gianluca on 11 December 2026 for Universal AI Council.
- Default product must remain usable without personal provider API keys, accounts or additional subscriptions. Prioritize permitted public anonymous endpoints, free community inference, openly licensed self-hosted models and browser/local integrations explicitly supported by providers. Distinguish public API endpoints (allowed) from requiring user-provided API credentials (not default).
- Personal API keys (LLMTR, Groq, OpenRouter, Google, etc.) are optional supplementary routes only, within verified free entitlements and with a hard zero-cost gate; never paid fallback, no automatic top-ups. Keys server-side in Secrets, never browser bundles or Git.
- Prefer top models or immediately lower tier; maximum two model variants per family, multiple providers may serve the same exact model without duplicate votes. Separate anonymous, optional key, and local routes in catalog/UI; a missing optional key must never disable anonymous routes.
- Require actual complete synthetic inference and quality testing before promotion. Preserve exact model IDs, provider, errors, quota/reset, latency and provenance; opaque aliases must not be presented as verified frontier models.
- Respect provider terms, quotas, authentication and access controls. No circumvention or undocumented private endpoints; public chat interfaces are not automatically authorized for external automation.
- Research chats and Work should prioritize new anonymous providers rather than asking owner to register for every service. Optional authenticated free routes remain useful, but not the foundation.
- This is a shared policy record, not a production deployment or a claim that code has already changed. No spending.

## UI clarification from owner
- Separate access catalogs: "Senza API personali", "Con API personali gratuite", plus explicit "Tutti i modelli". Fresh page opens anonymous mode by default; never implicitly select API-key routes.
- Search model/provider inside chosen catalog, and select all only for matching available rows. Distinguish access mode on each entry. Empty authenticated catalog until verified routes are active, never populate it with untested options.
- API modes require backend access-policy enforcement including synthesis/continue/retry once authenticated providers are implemented; anonymous mode must never trigger key-based inference. Existing backend is anonymous only.
- Implementation candidate: branch council/access-mode-ui-20261211. UI and catalog metadata implemented, mobile CI run 48843888218; no production merge or deploy. Coordinate with Work before integrating.
