# ArtVision NonStop — private pilot, 13 December 2026

Scope: choose visually autonomous extracts from paintings already selected for quality. Artist fame is not an aesthetic score. Preserve different subjects of one artwork, unsettling or unusual images, and all immutable originals. This branch is not deployed.

## Components
- private export: existing read-only R2 path and SHA verification; cache outside repository; no cloud writes.
- visual pilot: local Ollama Qwen3-VL; provisional editorial judgement by exact photo SHA and model digest.
- similarity: OpenCV multiscale pHash screening across the cached archive; candidate pairs only, bounded nearest neighbours, not exhaustive duplicate certification.
- pair review: two exact SHA-checked images, local visual reasoning, distinguish same motif from different compositions, keep uncertainty. No automatic exclusion or transitive merges.
- supervisor: Linux flock, sequential cycles and persistent cache, periodic refresh; no scheduled activation in this branch.

## Private pilot
Prerequisites: authorized Linux host, Node 20+, Python with existing project dependencies (OpenCV, NumPy, Pillow), util-linux flock, local Ollama with qwen3-vl:4b or :8b. Pin the model digest for each comparison. Keep all media and results outside this public repo; never copy token values into shell history or logs. Existing ArtVision private credential required only for read-only export. Check available disk, RAM, model license and hosting quota first.

Offline synthetic checks:
```sh
python tools/artvision_nonstop_similarity.py --self-test
node --check tools/artvision_nonstop_pilot.mjs
node --check tools/artvision_nonstop_pair_review.mjs
```
One private run using existing local media in PRIVATE_ROOT/images:
```sh
python tools/artvision_nonstop_supervisor.py /private/artvision-nonstop --offline --once
```
After authorized host and private R2 preflight, continuous run:
```sh
python tools/artvision_nonstop_supervisor.py /private/artvision-nonstop
```
No hosting is provisioned or activated by this commit. For actual restart after machine reboot use an authorized existing service manager. Legacy lock must be reconciled, not blindly deleted.

## Release gates
Use a stratified test of 200 authentic photos with known positive duplicate pairs, hard negative pairs (same artwork/different subjects), editorial keeps and ambiguous cases. Measure pair recall and false merges, verify preservation of visually distinct good images and compare model judgement to owner choices. Inspect native bytes; model resizing is not native-resolution proof. Search coverage includes all cached images but top-k and hash thresholds can miss pairs. Validate R2 listing completeness; existing helper fails closed if pagination is required. Never set globalComparisonComplete or curatedKeep from provisional output. Do not write gallery sidecars until real evidence, complete inventory, global comparison and producer contract are satisfied. Rights and social publishing remain HOLD. No costs, deletion, deployment or new cron authorized by this pilot.

Evidence: five synthetic checks on copied pHash/candidate functions passed in local OpenCV (including centered crop); no actual archive, model, full supervisor or R2 test yet. No production changes. Defaults (200 downloads, 40 pair reviews per cycle, five-minute idle) are pilot parameters, not quality quotas.

## Follow-up verification — 13 December 2026
Reproduced pHash functions in local OpenCV 4.13: four synthetic assertions passed, center crop returned as candidate; 2,294 synthetic fingerprint sets (11 views each) compared in 1.83 s on this temporary environment. This is not real-archive throughput or recall. Supervisor subprocess function independently exercised with synthetic credential: three checks passed (vision child never receives storage token; export child receives token; process-group timeout stops grandchild). Supervisor now limits vision attempts to 80 per cycle and removes unrelated credentials from child environments. GitHub read/write connection works; temporary Linux runtime has no Ollama and cannot resolve GitHub, so full end-to-end testing and persistent execution remain HOLD. Existing hourly photo-review automation remains active and its prompt now includes the NonStop constraints; no new cron, paid inference, gallery deployment or physical deletion. Cloudflare Containers require a paid plan and active runtime is metered; Workers AI free allowance does not establish available quota in this account. No provisioning or inference call made.

## Executed offline integration checks — 13 December 2026
Single-image worker blob 83f1a59dc37a9471c60e1919d289c2c692a203fb and pair worker blob d09e87f9a4d7fd6f5fe0c254f40c62134b687a20 were reconstructed locally; git hash-object matched the GitHub blobs exactly. Both passed Node syntax checks and executed under Linux with a loopback mock Ollama HTTP server and generated JPEG fixtures. Single-image checks: 8/8 (batch limit, resume, no repeated inference, provisional flags, HTTP 429 and 503 without penalties, malformed response cooldown, corrupted checkpoint isolation). Pair checks: 7/7 (distinct motifs protected, low confidence neutral, high confidence provisional, reversed pair cache reuse, outage without penalty, corrupted record isolation, source bytes unchanged). These test transport/state/safety behavior, NOT artistic model accuracy, real Ollama, R2 export, or sustained hosting. Reusable single-image harness tools/artvision_nonstop_smoke_test.py committed with an additional source-byte assertion; do not run it on a machine with real Ollama listening on port 11434. No deployment, cron, paid inference, gallery change or deletion. Temporary runtime lacks Ollama and cannot resolve GitHub via git; authorized connector reads/writes work. Real model calibration and persistent host remain HOLD.
