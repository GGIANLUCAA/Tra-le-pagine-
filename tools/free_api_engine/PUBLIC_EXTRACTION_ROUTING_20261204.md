# Public extraction routing — updated 2026-12-05

Status is based on actual GitHub runs, not on the mere existence of a provider API.

| Route | Current gate | Evidence |
|---|---|---|
| Octocrawl local | PILOT_PASS | 47344330818, 47344598158 |
| YouTube public feed | DATA_OK, 45 entries across 3 channels | 47352031816 |
| Mastodon account lookup/statuses | DATA_OK, 20 public posts across 2 instances | 47352609473 |
| Bluesky public author feed | DATA_OK; search 403 | 47351807721, 47352031816 |
| X oEmbed | Single post text, not timeline | 47351807721 |
| Facebook own page | Zernio read verified, 5 posts | prior connector read |
| Facebook third-party posts | HOLD, Graph HTTP 400 code 10 | 47434395687 |
| Instagram Business Discovery | HOLD, no linked professional account observed, relevant scope absent from granted list | 47434395687 |
| TikTok Display | HOLD authorization; oEmbed markup only | 47351807721 |
| eBay Browse | HOLD keyset aliases not configured | 47434395687 |
| Made-in-China, Subito, Gumtree, TrovoCamper | individual page Product/Offer schema candidates verified | 47434395687 |
| CamperOnLine, Marktplaats | PAGE_CORROBORATED_CANDIDATE | 47446443854, 47446699269 |
| Kleinanzeigen | PAGE_CORROBORATED_CANDIDATE, explicit EUR and visible price agreement, negotiable price and 20 listing photo URLs demonstrated | 47446699269, 47448773260 |
| Camperusati.eu | TEMPLATE_CORROBORATED_CANDIDATE, two agreeing EUR price cells and matching photo ID; no canonical identity | 47450498860 |
| Amazon | detail content present; structured price association not yet verified | 47434395687 |
| AliExpress, Vinted | list extraction succeeded earlier, individual detail not verified | 47434395687 |

## Routing rules
Prefer an approved platform API or a documented public feed, then reviewed public URLs with Octocrawl HTTP. Use browser rendering only for genuinely dynamic public pages, not for explicit access denials. Stop on 403/429 or authentication requirement. Keep candidate list URLs, individual product schema, and verified sale conditions as distinct states. Require same product identity, valid currency and numeric price, and evidence source. A product image URL is not a downloaded image; availability and price are provider statements and may be stale or conditional. Never infer a listed price from unrelated recommended items or footer text.

## Owner steps needed
- Meta: review the existing app's Page Public Content Access feature; approval is not guaranteed. Connect an Instagram professional account to the Facebook page and obtain the appropriate read permissions before Business Discovery. Do not request unnecessary write scopes. Official docs: https://developers.facebook.com/docs/graph-api/reference/page/ and https://www.postman.com/meta/instagram/documentation/6yqw8pt/instagram-api
- eBay: obtain production app credentials through https://developer.ebay.com/ (application access token, Browse API production access subject to eBay requirements). Use existing secret aliases EBAY_CLIENT_ID / EBAY_CLIENT_SECRET if authorized; never paste secret values into chat.
- TikTok: https://developers.tiktok.com/; approved Login Kit/Display API and user consent; not general competitor access.
- Do not retry explicit blocks or add paid services, recurring schedules or production integrations without separate authorization.

Evidence: evidence/official-item-pilot-20261204.json and previous dated social/market evidence files. One-shot workflow: .github/workflows/free-api-official-item-pilot.yml.

## Commercial adapter update — 2026-12-05
`product_schema.py` and `product_page.py` passed offline checks. Run 47437604218 returned 10/14 structured offer candidates (79 image references); run 47446443854 corroborated 5/7 page identities; run 47446699269 returned 5/5 page-corroborated candidates, including the first Kleinanzeigen EUR price. These are sample-level results, not site-wide coverage or verified sale conditions. Keep review_required and sale_conditions_verified=false. Evidence: evidence/product-page-acceptance-20261205.json. No production deployment.

Legacy nested-table parser correction passed offline tests and one live sample (47450498860). Kleinanzeigen negotiable EUR price and 20 image URLs passed 47448773260. Neither test establishes broad coverage or final sale conditions.

## Consolidated commercial evidence and authorization review
`evidence/commercial-evidence-snapshot-20261205.json`: 26 positive observations, 17 distinct listing URLs, 8 sites, 11 page-corroborated candidates, 2 template/URL-match candidates, 4 schema-only candidates; no price conflicts within this small historical sample. All remain review-required. Do not equate distinct URL with distinct physical vehicle. No current inventory claim.
AutoScout24 IT: previous HTTP pilot partial; HOLD_AUTOMATED_ACCESS. The professional terms explicitly restrict automated queries: https://www.autoscout24.it/azienda/termini-e-condizioni-generali-per-i-professionisti/ . No additional automated requests without appropriate authorization. Official partner/dealer API access and purpose must be checked for the relevant market; the Swiss API does not establish Italian market permissions. All other sites need a provider-specific terms, retention, privacy and commercial-use review before recurring extraction.

## Unified commercial batch adapter
`commercial_batch.py` provides an offline historical report and an explicitly gated live-listing interface. Default mode reads the existing evidence snapshot and performs no network operations. Examples:

```sh
python tools/free_api_engine/commercial_batch.py --self-test
python tools/free_api_engine/commercial_batch.py --max-eur 5000 --out commercial-review.json
```

Live mode is opt-in only after provider-specific access/terms review and a reviewed manifest of at most 10 listing URLs. Each row must carry `url`, `access_review: APPROVED`, and an actual `review_reference`. This is a declared review gate, not independent verification of rights. Exact supported hostname/path, no queries/fragments, no discovered-link following, sequential requests, local API only, 8 MB cap, 1s delay, provider stop on 401/403/429 or blocked status, reject missing/mismatched final URL and truncated HTML. Keep Octocrawl loopback-only with appropriate outbound redirect/DNS/private-address restrictions before live operation; the post-fetch final URL check alone cannot prevent outbound redirects. No live manifest supplied or new external extraction in the offline acceptance run. The previously recorded portal samples are not present-day offers or production approval. Existing access holds remain in force.
