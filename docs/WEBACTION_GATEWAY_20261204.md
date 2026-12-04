# WebAction gateway V1 — public requests only

For ChatGPT conversations with an authorized GitHub connector, after this gateway is merged and tested on main:

1. Create a single new file requests/webaction/<unique-id>.json on main, in a single commit containing no other file changes. Example body:
   {"version":1,"request_id":"met-probe-001","action":"public_probe","target":"met"}
2. Fetch commit workflow runs with event push; locate WebAction - Request gateway for that exact SHA.
3. Read the job conclusion, logs and artifact receipt.json. A receipt PASSED must match the request_id and target. Never interpret queued as completed.
4. Report HOLD on invalid requests, blocked sites or missing run. Do not retry endlessly. Use a new unique id only for an explicitly justified new execution.

Allowed targets: met, iana, example. Example may fail content validation despite HTTP 200. No arbitrary URLs, JS, secrets, account sessions, public uploads or social publication. The repository and artifacts are public: do not include private data. This is a bounded GitHub request channel, not a standalone HTTP API or automatic ChatGPT conversation continuation. No schedule or paid API.

The PR self-test validates rejected fields and executes a synthetic MET request. The real main push path must be tested separately before claiming end-to-end availability. Existing project engines are unchanged.

## Catalog output (candidate integration)
For target met, the pilot validates the exact object ID and typed public-domain metadata, returns title, artist, date, object URL and candidate image URLs in met-record.json and report.json. Rights and artistic review remain pending. This is a fixed single-object demonstration, not a bulk image downloader. Browser Use is intentionally not required for deterministic catalog requests: the library is open source but its model and hosted browser may cost money. Prefer ChatGPT as the planner and bounded Playwright as the executor until a separately verified zero-cost model is available. Authenticated targets require a separate private environment.
