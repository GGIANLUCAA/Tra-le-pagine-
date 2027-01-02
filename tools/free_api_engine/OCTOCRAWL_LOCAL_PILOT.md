# Octocrawl 0.8.13 — local pilot approved, production HOLD

2026-12-04. Original run 47343227274: missing better-sqlite3 native binding because installation disabled scripts. Rebuild only this dependency, confirmed SELECT 1. CLI and local HTTP API verified on four public pages in run 47344330818. See evidence/octocrawl-local-pilot-20261204.json.

## Isolated installation (Node 22.13+; tested 22.23.5)
Use a dedicated empty directory, no project secrets:
```sh
npm install --ignore-scripts --no-audit --no-fund octocrawl@0.8.13
npm rebuild better-sqlite3 --ignore-scripts=false --foreground-scripts
node -e 'const d=new(require("better-sqlite3"))(":memory:"); console.log(d.prepare("select 1").get());d.close()'
node_modules/.bin/octocrawl serve --host 127.0.0.1 --port 8787
```
From the repository in a separate process:
```sh
python tools/free_api_engine/octocrawl_client.py https://www.iana.org/help/example-domains --allow-host www.iana.org
```
Use --whole-page only when all visible links/images are needed. It includes menus and logos; filter relevance separately. Images are URL candidates, not downloaded assets. The adapter is for manually reviewed public hosts only, not arbitrary untrusted URLs. Its final-host check is after fetch; enforce outbound network policy and redirect/private-address safeguards before exposing any service. No hosted Octocrawl calls. No persistent server or scheduled jobs created. CLI/API runs on Linux CI; Android installation untested.

## Routing recommendation
Jina Reader for simple text; Octocrawl for structured images, links, tables and evidence, or when Jina is unavailable. Use existing dedicated museum APIs first for artwork metadata and original media. ContextFetch remains unverified (prior timeout); do not replace search APIs with a URL reader. Respect robots, rate limits and licenses. No claim of anti-bot or JS capability (Chromium not installed). Octocrawl server/CLI AGPL-3.0; use as a separate process and review obligations before distribution or network deployment. No production merge or deployment. Test additional museum URLs, content recall and sustained resource usage before promoting.
