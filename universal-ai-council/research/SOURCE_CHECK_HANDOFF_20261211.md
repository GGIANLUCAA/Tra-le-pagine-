# Work handoff — source metadata verification
Base 4463c09b2cc958376149cadc64ba0345cea1fe99; previous offline CI 48785206785 (19/19).
Branch council/source-check-20261211. CI trigger commit 6db95dd55e8779992a30b153f7446487798de13d. Check actual run for offline and real Crossref evidence.

## New function
Add a line to the question: `Fonte DOI verificabile: 10.1038/171737a0`.
The engine queries only public Crossref REST API (https://api.crossref.org/works/) for one explicitly supplied DOI per round. No credentials, paid API, redirects, arbitrary target URLs, AI-generated URLs, or inference calls added. Response limited to 512 KiB and six-second timeout; 24-hour cache for matching records and Crossref 404, 24-hour pause on 429/503. DOI syntax deliberately restricted to safe supported subset; rejection does not mean nonexistent. Crossref public access: https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication.
Evidence records matching DOI, title, up to 8 authors, publication year, journal, publisher, type, observed timestamp, cache state, source endpoint and explicit limitations. Saved before inference and exposed via existing authenticated round evidence API, UI and export. Metadata sent as untrusted evidence to judge, not instructions. Crossref 404 means only not found in Crossref. No claim verification, full text review, or retraction check yet. No arbitrary web scraping. No personal data in public test.

## Next priorities
Read CI results and live metadata test. Coordinate with Work before integrating branches. Add other authoritative registries where permitted, claim-level evidence and explicit source passages (with copyright/length controls), never confuse metadata lookup with verifying a claim. Keep no new costs, no main merge/deploy, Android-only operation. No promise of background execution.
