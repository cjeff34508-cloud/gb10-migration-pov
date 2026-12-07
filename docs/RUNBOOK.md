# Atlas runbook (step 5.4)

**For:** the platform on-call engineer running Atlas on the GB10. Each alert in
`deploy/observability/prometheus/alerts.yml` links to a section here.
**Rule of thumb:** the box runs **one model at a time** and must keep **≥ 10 GiB MemAvailable**. Unified memory means
memory pressure can hang the whole box, so memory alerts come first.

All commands run as user `pov` in `~/gb10-migration-pov` unless stated.

## Where things are

| Service | Port (127.0.0.1) | Start | Stop |
|---|---|---|---|
| Local model (vLLM, Qwen3.6-35B-A3B-FP8) | 8710 | `deploy/vllm/start-model.sh` (guards, ~5–8 min) | `deploy/vllm/stop-model.sh` |
| Atlas app / mock ITSM / approvals | 8700 / 8704 / 8705 | `ATLAS_PROVIDER=hybrid deploy/atlas/start-atlas.sh` | `deploy/atlas/stop-atlas.sh` |
| Knowledge index (pgvector) | 5434 | `docker compose --env-file ~/.config/pov/secrets.env -f deploy/compose.yaml up -d pgvector` | `… stop pgvector` |
| GLPI (demo ITSM) | 8720 | `docker compose --env-file ~/.config/pov/glpi.env -f deploy/glpi/compose.yaml up -d` | `… stop` |
| Prometheus / Alertmanager / Grafana | 9090 / 9093 / 8703 | `docker compose --env-file ~/.config/pov/secrets.env -f deploy/observability/compose.yaml up -d` | `… stop` |

- **Dashboard:** Grafana → folder "Atlas PoV". The admin password is in `~/.config/pov/secrets.env`.
- **Alert log:** `logs/alerts.jsonl`.
- **Audit of every model call:** `logs/audit.jsonl` (no prompt text; reasons for every escalation).

## Kill switch: LOCAL_ONLY
**What it does:** `ATLAS_LOCAL_ONLY=1` blocks every cloud call: escalations, failover and W4.
- In hybrid mode, W4 then runs on the GB10.
- Blocked escalations are counted (`atlas_escalations_blocked_total`), so you can see what the cloud would have handled.

**Use it when:**
- a data-protection incident is suspected (`AtlasEgressBlocked`)
- the cloud vendor is compromised or unavailable
- the CISO asks

**To turn it on:**
```bash
deploy/atlas/stop-atlas.sh
ATLAS_PROVIDER=hybrid ATLAS_LOCAL_ONLY=1 deploy/atlas/start-atlas.sh
```
To turn it off, restart without `ATLAS_LOCAL_ONLY`. The "LOCAL_ONLY switch" panel shows the current state.

## model-down
**Alert:** `AtlasModelDown` (vLLM not scraped for 1 min).

**Effect while down:** in hybrid mode, W1–W3 fail over to the cloud automatically. The cloud bill rises, and you can watch it on the "Calls by backend" panel. With LOCAL_ONLY on, chat fails until the model is back.

1. `docker ps -a --filter name=pov-vllm`, then `docker logs --tail 50 pov-vllm`. Look for out-of-memory, CUDA errors or an engine crash.
2. **Memory check first:** `free -g`. If MemAvailable is under 70 GiB, find what else holds memory before restarting. The start script refuses anyway (mem-guard).
3. **If `docker run --gpus` fails with CUDA error 999 after a reboot:** regenerate the CDI spec with `sudo nvidia-ctk cdi generate --output=/etc/cdi/nvidia.yaml`.
4. **Restart:** `deploy/vllm/stop-model.sh; deploy/vllm/start-model.sh`. Ready in about 5–8 minutes; the drill time is in the 5.4 results.
5. **Verify:** run `.venv/bin/python deploy/vllm/probe.py` and expect 7/7. If the first probe after a warm restart fails one check, run it once more (known: 6/7 then 7/7, postmortem item).
6. **Check the Atlas app's run guard:** `curl -s 127.0.0.1:8700/api/run` should show `"halted": null`.
   - Since ADR-034 (CP-5), the app's guard counts only paid (cloud) calls, so a local-model outage no longer halts it.
     Before that, two local errors in a row halted it and chat returned HTTP 503 until a restart (2026-12-07 drill).
   - **If it is halted anyway** (paid calls failed, e.g. during failover to a cloud that was also failing): read the
     `halted` reason, fix the cause, then restart with `deploy/atlas/stop-atlas.sh` and `start-atlas.sh` in the same mode.
7. **Confirm:**
   - a chat succeeds
   - the alert resolves in Grafana
   - `logs/alerts.jsonl` has a `resolved` line

## app-down
**Alert:** `AtlasAppDown`.
1. Check the logs: `tail -50 logs/atlas/app.log` (also `itsm.log` and `approvals.log`).
2. Restart with `deploy/atlas/stop-atlas.sh`, then start it in the mode you need (see the table above).
3. **Check the app needs:**
   - pgvector up (retrieval)
   - `secrets.env` readable
   - in hybrid mode with cloud allowed, the API keys present

## slow
**Alerts:** `AtlasFirstTokenSlow` (chat p95 first token > 2 s for 5 min, measured by the gateway on W1, and only
with at least 0.1 chats/s; CP-5) or `AtlasQueueBacklog` (> 10 queued).
- **Right after a model restart** the prefix cache is cold and the first chats are slower. The traffic condition keeps
  a handful of slow chats from paging; if it fires, the slowness is real and sustained.
- **Decode speed is the limit, not memory** (4.5 and ADR-031): one GB10 decodes about 130–220 tok/s in total.
- **Check load:** look at "Requests running / waiting" and "Decode throughput".
- **Sustained at normal load:** the box is undersized. This is the ADR-031 sizing case: add nodes behind a load balancer.
- **During a spike:** you can shed load to the cloud by switching to hybrid if you're in gb10 mode. Do it only within the budget, and never while LOCAL_ONLY is in force.
- **Don't** raise `max-num-seqs` or the KV cache: memory isn't the bottleneck, and it risks the box.

## memory-low
**Alert:** `AtlasMemoryLow` (MemAvailable < 10 GiB). **Act immediately:** below this the box can hang and need a power cycle.
1. **See what's using memory:** `docker stats --no-stream` and `ps aux --sort=-rss | head`.
2. **Stop anything not part of Atlas.** The one-model rule means a second model must never be running.
3. **If memory is still falling:** stop the model with `deploy/vllm/stop-model.sh`. In hybrid mode, chat fails over to the cloud.

## errors
**Alert:** `AtlasErrorRate` (> 5% of model calls failing).
1. **Find which calls fail:** the "Model call outcomes" panel splits them into `error`, `refused`, `invalid`, `truncated` and `blocked`.
2. **Look at the failures:** `tail -200 logs/audit.jsonl | grep -v '"outcome": "ok"'`.
3. **By type:**
   - **`error` on vllm:** see model-down.
   - **`error` on claude/gemini:** vendor outage or quota. W2 fails over Claude → Gemini; W4 falls back to the box.
   - **`invalid` on vllm (W2 JSON):** check the ADR-026 serving flags are in effect (MTP off, xgrammar).
   - **A run halted by its RunGuard:** it stays halted until restarted. Read `GET /api/run`. The app's guard counts only paid calls (ADR-034); batch and evaluation guards count every call.

## spend
**Alerts:** `AtlasCloudSpendWarning` (≥ 80% of a cap) or `AtlasCloudSpendBurn` (> $1 in an hour; the hybrid plan is about $0.47 an hour).
1. **See which workload spends:** the "Cloud $ per hour by workload" panel.
2. **A burn spike with model-down:** the failover is working as designed. Fix the model first.
3. **A burn spike with high escalation share:** see escalations.
4. **At the hard cap:** the gateway refuses cloud calls on its own, and escalations then stay local.

## escalations
**Alert:** `AtlasEscalationSpike` (over half of one workload's local answers handed to the cloud for 15 min). The replay baseline is W1 35%, W2 27%, W3 10%.
1. **Find the reason:** the "Escalations by reason" panel shows it, for example `w1_refusal` or `w3_tool_error`.
2. **`w1_refusal` jumped:** check that the knowledge index is healthy (pgvector up, recent re-index OK). Empty retrieval makes the local model say "the sources don't answer".
3. **`w3_tool_error` jumped:** the ITSM or approval service is failing. Check `logs/atlas/itsm.log`.
4. **`local_unavailable`:** see model-down.

## egress
**Alert:** `AtlasEgressBlocked`.
- **What happened:** a cloud call was stopped because personal data remained after redaction (ADR-025). Nothing left the box.
1. **Find the blocked call:** `grep EgressBlocked logs/audit.jsonl`. It records the workload and a request hash, never the text.
2. **If it repeats:** turn on LOCAL_ONLY (above) and inform security. A new personal-data format the redactor misses is a data-protection defect.
