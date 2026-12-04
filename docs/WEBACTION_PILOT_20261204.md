# WebAction Engine — pilot V1 (2026-12-04)

Purpose: reusable, bounded browser execution from GitHub Actions, controlled from Android or an authorized repository client. This is a pilot, not a deployed API or an autonomous AI agent.

## Run
After review, passing CI and integration into the default branch, open Actions → WebAction - Playwright pilot → Run workflow → select all/example/iana/met. On the pilot branch, pull requests run the smoke test automatically. No recurring schedule. Standard runner, 8-minute timeout, no paid API or secrets.

## Evidence
The workflow produces report.json, a local screenshot, a verified fixture download and screenshots for successful public probes. Review the report for individual target failures: overall PASS means at least one external target passed plus all fixture checks; it does not mean every target passed. Artifacts expire after seven days and must contain public/synthetic material only.

## Safety and scope
The repository is public. Do not commit credentials, cookies, personal data or private files. Public probes are read-only and use fixed URLs; no generic arbitrary URL or browser scripting endpoint. No ChatGPT interface automation, CAPTCHA bypass, login, account modification, publication or purchases. File selection is a local fixture, not an external upload. No recurring automation or existing engine modifications. Before adding authenticated sites, use a separate private environment and reviewed credential management, per-site authorization, allowlists, egress controls, and audit evidence.

## Next gates
1. Confirm this exact workflow's CI and inspect evidence.
2. Review and integrate the pilot, verify manual dispatch on default branch.
3. Add structured, reviewed commands and a bounded connector for authorized projects, with explicit policy and per-site tests.
4. Evaluate Browser Use only if deterministic Playwright is insufficient; verify model and hosting cost first.
5. Connect ChatGPT through supported GitHub or private plugin/API workflows, not the consumer interface. Do not claim an always-on API until deployed and verified.

Prior pilot run 47314147280 passed install and local fixture actions, failed the external assertion; this revision adds individual diagnostics and alternative public targets.
