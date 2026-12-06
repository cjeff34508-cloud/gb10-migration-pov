#!/usr/bin/env bash
# Start Atlas (step 2.5) on 127.0.0.1: mock ITSM :8704, approval service :8705, app :8700. CPU only, no GPU.
# Needs pov-pgvector running (KB retrieval) and secrets.env. Opening the app costs nothing; every chat message is a
# paid Claude call (PM approval for paid runs, ADR-010/016).
set -euo pipefail
cd "$(dirname "$0")/../.."
. .venv/bin/activate
set -a; . "$HOME/.config/pov/secrets.env"; set +a
# Default is the cloud (paid per message). ATLAS_PROVIDER=gb10 serves the demo from the local model ($0);
# ATLAS_ITSM=glpi uses GLPI on :8720 (option B); ATLAS_TOOLS=mcp routes tool calls over MCP (option A).
export ATLAS_PROVIDER="${ATLAS_PROVIDER:-claude}"
# Every app process runs under a per-run cap (default $0.25); a halted run refuses further calls until restarted.
export ATLAS_RUN_CAP_USD="${ATLAS_RUN_CAP_USD:-0.25}" ATLAS_RUN_NAME="${ATLAS_RUN_NAME:-atlas-app-$(date +%Y%m%d-%H%M)}"
mkdir -p logs/atlas
start() { # name port module
  if [ -f "logs/atlas/$1.pid" ] && kill -0 "$(cat "logs/atlas/$1.pid")" 2>/dev/null; then echo "$1 already running"; return; fi
  nohup uvicorn --factory "$3" --host 127.0.0.1 --port "$2" > "logs/atlas/$1.log" 2>&1 &
  echo $! > "logs/atlas/$1.pid"; echo "$1 started on 127.0.0.1:$2 (pid $!)"
}
start itsm 8704 atlas.itsm.api:create_app
start approvals 8705 atlas.itsm.approvals:create_app
sleep 2
start app 8700 atlas.app.web:create_app
for p in 8704 8705 8700; do for _ in $(seq 30); do curl -fs -o /dev/null "http://127.0.0.1:$p/docs" && break; sleep 1; done; done
echo "Atlas: http://127.0.0.1:8700  (approver screen: /approver)"
