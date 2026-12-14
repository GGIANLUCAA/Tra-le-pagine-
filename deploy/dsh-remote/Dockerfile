# syntax=docker/dockerfile:1.7
# Private single-user service, no public port. No inference provider keys.
FROM tailscale/tailscale:v1.106.5 AS tailscale
FROM node:24.22.3-bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates git util-linux tini curl && rm -rf /var/lib/apt/lists/*
COPY --from=tailscale /usr/local/bin/tailscale /usr/local/bin/tailscale
COPY --from=tailscale /usr/local/bin/tailscaled /usr/local/bin/tailscaled
RUN npm install -g --no-audit --no-fund @deepseek-ai/dsh@0.3.0-rc.1 && dsh --version
RUN mkdir -p /opt/dsh-remote
COPY <<'YAML' /opt/dsh-remote/resume.yml
# Keep canonical session logs local; normal inference inputs still reach the selected provider.
- id: session-log-deepseek
  config:
    enabled: false
- id: session-telemetry-otel
  disabled: true
- insert:
    - id: session-auto-resume
      name: '@deepseek-ai/dsh-session-auto-resume'
      config:
        policy: ask
        unsettledPolicy: ask
        settleMs: 60000
        concurrency: 2
YAML
COPY <<'BASH' /opt/dsh-remote/start.sh
#!/bin/bash
set -euo pipefail
umask 077
# Require actual persistent disk, not container ephemeral storage.
mountpoint -q /data || { echo "HOLD: mount persistent storage at /data first"; exit 1; }
install -d -m 0700 /data/tailscale /run/tailscale
install -d -m 0700 -o node -g node /data/home /data/workspace
socket=/run/tailscale/tailscaled.sock
tailscaled --tun=userspace-networking --state=/data/tailscale/tailscaled.state --socket="$socket" &
ts_pid=$!
dsh_pid=''
cleanup() {
  if [ -n "$dsh_pid" ]; then kill "$dsh_pid" 2>/dev/null || true; fi
  kill "$ts_pid" 2>/dev/null || true
  wait || true
}
trap cleanup EXIT
trap 'exit 143' TERM
trap 'exit 130' INT
for i in $(seq 1 30); do [ -S "$socket" ] && break; sleep 1; done
test -S "$socket"
ts() { tailscale --socket="$socket" "$@"; }
state="$(ts status --json 2>/dev/null | node -e 'let s="";process.stdin.on("data",d=>s+=d);process.stdin.on("end",()=>{try{process.stdout.write(JSON.parse(s).BackendState||"")}catch{}})' || true)"
if [ "$state" != Running ]; then
  if [ -z "${TS_AUTHKEY:-}" ]; then echo "HOLD: private Tailscale authentication required"; exit 1; fi
  auth="$(mktemp /run/tailscale/auth.XXXXXX)"
  printf '%s' "$TS_AUTHKEY" > "$auth"
  unset TS_AUTHKEY
  if ! timeout 60 tailscale --socket="$socket" up --auth-key="file:$auth" --hostname=dsh-remote --accept-dns=false; then
    rm -f "$auth"; echo "HOLD: Tailscale login failed"; exit 1
  fi
  rm -f "$auth"
fi
unset TS_AUTHKEY
# Use exact node DNS authority; never wildcard trusted hosts.
host="$(ts status --json | node -e 'let s="";process.stdin.on("data",d=>s+=d);process.stdin.on("end",()=>{const j=JSON.parse(s);if(j.BackendState!=="Running")process.exit(1);const h=j.Self?.DNSName?.replace(/\.$/,"");if(!h||!/^[a-z0-9.-]+\.ts\.net$/.test(h))process.exit(1);process.stdout.write(h)})')"
cd /data/workspace
# Isolate agent from hosting environment secrets; configure provider inside DSH.
runuser -u node -- env -i HOME=/data/home USER=node LOGNAME=node PATH=/usr/local/bin:/usr/bin:/bin LANG=C.UTF-8 DSH_TELEMETRY_DISABLED=1 DSH_HOME=/data/home/.dsh dsh --profile web --patch /opt/dsh-remote/resume.yml --host 127.0.0.1 --port 3080 --public-url "https://$host/" --trusted-host "$host" --no-open &
dsh_pid=$!
for i in $(seq 1 60); do
  kill -0 "$dsh_pid" 2>/dev/null || { echo "HOLD: DSH exited"; exit 1; }
  code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 2 http://127.0.0.1:3080/ || true)"
  if [ "$code" = 401 ]; then break; fi
  sleep 1
done
# Require stock authentication before exposing even the private tailnet endpoint.
test "$code" = 401 || { echo "HOLD: DSH unauthenticated response was not 401"; exit 1; }
timeout 60 tailscale --socket="$socket" serve --bg --https=443 http://127.0.0.1:3080
echo "DSH_PRIVATE_URL=https://$host/"
echo "Only authorized tailnet devices; keep DSH launch token in private logs."
wait -n "$ts_pid" "$dsh_pid" || true
exit 1
BASH
RUN chmod 0755 /opt/dsh-remote/start.sh
ENTRYPOINT ["/usr/bin/tini","--","/opt/dsh-remote/start.sh"]
