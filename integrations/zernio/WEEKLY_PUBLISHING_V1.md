# ArtVision / visionevideo: weekly publication plan V1 (26 November 2026)

Status: offline planner only; no live writer enabled, no posts created, no cron. Use weekly-plan-v1.mjs with a private manifest. Never commit private media, signed URLs, receipts or secrets.

Owner requests capacity 5–10 videos/day, calendar 7 days, Facebook only, organic, original JPG 1080x1920, descriptions and rights. Start 5/day as a proposed ramp-up after a successful single draft and controlled real publication; increase to 10 only after reviewing delivery errors, reach, viewer retention and account status. No guarantee of reach, monetization or account safety. Distinct works and content, no four near-identical variants on same week. Only separately publication-authorized content, rights and QA passed; skip defects, incomplete assets or missing slots. Existing publication permissions are not expanded by this file.

Slots Europe/Rome: 5/day 08:00,11:00,14:00,17:00,20:30; 10/day 08:00,09:30,11:00,12:30,14:00,15:30,17:00,18:30,20:00,21:30. Re-evaluate against Insights. Before enabling: check Zernio API permissions, exact Page, published AND scheduled posts (including outside Zernio), full pagination, review pending operations, reconcile IDs. Planner requires fresh complete audit flags, not proof by itself. Use private state/lock and stable idempotency per authorized version; no duplicate retry after uncertain POST.

Docs checked 26 November:
- https://docs.zernio.com/pricing : first 2 connected accounts free, unlimited posts subject to operational limits. Do not purchase or add paid accounts.
- https://docs.zernio.com/guides/rate-limits : honor rate/cooldown and Retry-After; no attempts to bypass limits or rotate accounts/keys.
- https://docs.zernio.com/guides/media-uploads : temporary media expires after 7 days; upload near publication (planned 48h window), not all assets at once; re-read SHA256 of MP4 and original JPG. A week of internal calendar is not a week of already confirmed Zernio scheduled posts.
- https://docs.zernio.com/platforms/facebook : Reel 3–60 s; longer approved videos use supported feed route, no automatic truncation; max file/duration requirements rechecked at upload. Facebook may display feed videos as Reels.
- https://about.fb.com/news/2025/04/cracking-down-spammy-content-facebook/ and https://about.fb.com/news/2026/03/rewarding-original-creators-on-facebook/ : relevant captions, restrained hashtags, substantive original editing/narration, no spam, engagement manipulation or rights shortcuts.

Activation gate: ZERNIO_API_KEY securely provisioned (not in chat); verified private media access; inspect API schema; one authorized draft with exact original separate thumbnail, verify readback. Then schedule approved test in a new future slot and verify actual Facebook result including thumbnail; only then enable limited queue. If Meta/Zernio restrict posting, stop affected account; do not switch providers to evade restriction. No automated Facebook logins. Do not call alternatives until authorized and tested. If any capability/receipt is missing do not report success.
