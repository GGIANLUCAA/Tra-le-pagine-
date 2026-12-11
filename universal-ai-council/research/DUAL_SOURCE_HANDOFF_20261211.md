# Work handoff — Crossref and Europe PMC
Base: 070eaa4a497650d9d9823e31d8f0b4b3339811c1; prior CI 48785913449: 24 offline + 1 real Crossref pass. Branch council/dual-source-20261211; CI run 48786541622, trigger commit 2f8d53d28d95350cea25b01d4d6808f9cca38eaf. Check actual logs for final results.

## Feature
Optional user lines:
```
Fonte DOI verificabile: 10.1038/171737a0
Fonte biomedica verificabile: 10.1038/171737a0
```
The second uses only the official Europe PMC search endpoint, exact DOI, bounded JSON, six-second timeout and no redirects. Both registries have independent 24-hour caching and cooldown. No API credentials, paid API, extra AI inference calls, arbitrary URLs or model-supplied network targets. Evidence saved before inference, retained through synthesis failure, rendered in Android UI and Markdown exports. If both records match DOI, compare normalized titles and years. A difference is not proof of fraud. Distinguish retracted publication from retraction notice, or no explicit flag in returned publication types. No flag does not imply no retraction; no full text or scientific claim verification.

Tests include simulated provider failure, DOI matching, cache, source provenance and live queries of a known DOI and a historically retracted paper. Never equate successful metadata retrieval with validation of a claim.

## Deployment milestone
Work's read-only Cloudflare plan check succeeded in run 48785916993: default_workers_free_confirmed. Deployment skipped. Application branch council/android-only has advanced independently; reconcile with Work before integrating changes. No merge to main or deployment in this branch. Before public activation, recheck account and quotas; keep within verified free usage. Android device acceptance and live UI remain unverified. Next priority is consolidating tested branches and actual mobile delivery rather than endlessly adding isolated features.
