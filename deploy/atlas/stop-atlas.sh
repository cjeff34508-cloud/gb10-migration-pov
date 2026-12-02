#!/usr/bin/env bash
# Stop the Atlas services started by start-atlas.sh.
cd "$(dirname "$0")/../.."
for n in app approvals itsm; do
  f="logs/atlas/$n.pid"
  if [ -f "$f" ] && kill "$(cat "$f")" 2>/dev/null; then echo "$n stopped"; else echo "$n not running"; fi
  : > "$f"
done
