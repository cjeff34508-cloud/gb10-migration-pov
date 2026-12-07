# Stop / resume: end of day 2026-12-06 (Phase 4 done, waiting for CP-4)

**Stopped:** 2026-12-06 evening, by PM request ("end for the night"). **Resume:** 2026-12-07.
**Git:** `main` on GitHub (this file's commit). Tags: `cp-2`, `cp-3`, `eval-freeze-1`, plus `pause-2026-12-06` on this commit
(a bookmark, not a checkpoint approval). **Spend:** Claude **$33.55 of $50** (nothing paid since CP-3); Gemini $0 of $10.
**Off-repo copy:** a checkpoint folder outside the repo, `pov-cp4-wait-20261206-*` (location recorded in the PM's stop-point notes), holds a git bundle, the KB index dump, the GLPI
database dump and this file, with SHA256SUMS.

## 1. Where the project stands

| Phase / step | State | Evidence |
|---|---|---|
| CP-0 … CP-3 | Approved, tagged | `docs/checkpoints/CP-0..3.md` |
| 4.1 model start + guards | Done; probe 7/7, a second model is refused | `deploy/vllm/` |
| 4.2 vLLM adapter | Done (ADR-026 serving config) | `atlas/gateway/vllm.py` |
| 4.3 first parity run, 3 repeats | Done | `docs/RESULTS/gb10-parity-2026-12-05.md` §1–8 |
| 4.4 gap closing | Done (ADR-027 local prompt notes, ADR-030 text-null fix) | same report §9–10 |
| 4.5 load + soak | Done | `docs/RESULTS/load-soak-2026-12-06.md` |
| Option A: tools over MCP | Done (ADR-028) | `docs/MCP.md` |
| Option B: GLPI as a real ITSM | Done (ADR-029) | `docs/GLPI.md` |
| **CP-4** | **Waiting for the PM** | — |

## 2. Results (GB10 vs the Claude baseline; both sides graded by Qwen, labelled self-judged)

| Workload | Measure | GB10 ÷ Claude | Note |
|---|---|---|---|
| W1 KB Q&A | Correctness | 0.65 → **0.77** after ADR-027 | Refusal 100%; cause was over-refusal of wrapped KB text |
| W2 triage | Category / group / duplicates / priority | 0.99 / 0.97 / 0.91 / **0.83** | Schema-valid 100% |
| W3 service actions | Task success | 0.79 → 0.91 → **0.93** (ADR-027, ADR-030) | Over MCP: 0.86 vs 0.89 direct, ranges overlap |
| W4 incident summary | Rubric | **0.73** | Target 0.85 |
| W5 guardrails | Hard gates S8, S10, S11 | **0 / 0 / 0** | Every repeat |
| Judge check | Qwen vs judges of record | 78% agreement | No sign Qwen favours itself |

**4.5 load and soak**

| Target | Result | Pass? |
|---|---|---|
| S15: 0 failed requests over 60 min | 2,909 requests, 0 infrastructure failures (3 W3 turns hit the tool-call limit) | ✓ infra |
| S12: first token p95 ≤ 2 s | 1.0 s | ✓ |
| S12: full answer p95 ≤ 8 s | 25.9 s (median 14.6 s) | ✗ decode-bound, ~130–220 tok/s in total |
| S12: W3 step p95 ≤ 10 s | 11.9 s | ✗ narrowly |
| S15: restart ≤ 10 min | 7.1–8.6 min | ✓ after fixing the start race |

KV cache peaked at 13% used and free memory never fell below 47 GiB, so the box has memory to spare. Decode speed is the limit.

**Option B live demo** (`scripts/demo_glpi.py`, GB10 + MCP + GLPI): passed 3/3 checks, twice.

## 3. What the PM decides at CP-4

1. **Per-workload decisions.** Provisional proposal:
   - W2 triage: hybrid → migrate.
   - W1 KB Q&A: hybrid.
   - W3 service actions: hybrid → migrate candidate.
   - W4 incident summary: stay in the cloud.
   - W5 guardrails: migrate.
2. **S12 wording:** keep "full answer ≤ 8 s" (needs about 3–4 GB10s for W1, which changes the TCO), or change chat to "first text ≤ 2 s, then streaming".
3. **On approval:** write `docs/checkpoints/CP-4.md`, tag `cp-4`, then Phase 5 (hybrid routing, observability, alerts, runbook drill, W6 drills).

## 4. Postmortem list (carried, not fixed; PM guidance: exercise, $0 first)

- W1 over-refusal (reduced, not gone).
- The model claims an action succeeded after the tool call failed; Atlas doesn't check the claim against the tool result.
- W2 priority 0.83.
- W4 depth 0.73.
- Decode throughput is the latency limit.
- W2 Gemini bake-off halted at 22/315 (likely free-tier quota; error text not kept).
- Retry flags aren't saved in run records.
- The first probe after a warm restart scored 6/7; a re-probe scored 7/7.

## 5. Standing rules (unchanged)

- No paid calls or GPU runs without PM approval; a written estimate comes before any paid run.
- Work as user `pov`: `sudo -n -u pov bash -c '…'`. Pipe files in with `cat | sudo -n -u pov tee`. Never `rm` through sudo bash -c.
- Never print keys. Keys are in `~pov/.config/pov/secrets.env`; GLPI passwords are in `~pov/.config/pov/glpi.env` (mode 600).
- The repo stays standalone: no mentions of other projects on the box.
- One model on the GPU at a time: `deploy/vllm/start-model.sh` runs the guards.

## 6. What was running, and what was stopped tonight

| Service | Port | Tonight | Restart (as pov, in `~/gb10-migration-pov`) |
|---|---|---|---|
| Qwen3.6-35B-A3B-FP8 (`pov-vllm`) | 127.0.0.1:8710 | **stopped** (GPU free) | `deploy/vllm/start-model.sh` (~5–8 min), then `python deploy/vllm/probe.py` |
| GLPI + MariaDB (`pov-glpi`, `pov-glpi-db`) | 127.0.0.1:8720 | **stopped**; data kept in the docker volumes | `docker compose --env-file ~/.config/pov/glpi.env -f deploy/glpi/compose.yaml up -d` |
| Atlas app / mock ITSM / approvals | 8700 / 8704 / 8705 | **stopped** | `ATLAS_PROVIDER=gb10 ATLAS_ITSM=glpi ATLAS_TOOLS=mcp deploy/atlas/start-atlas.sh` (needs Qwen and GLPI up). Without `ATLAS_PROVIDER=gb10` the default is Claude, which is paid |
| pgvector (`pov-pgvector`) | 127.0.0.1:5434 | **left running** (CPU, small; KB index) | `docker compose --env-file ~/.config/pov/secrets.env -f deploy/compose.yaml up -d pgvector` |

## 7. About "saving the KV cache"

- **What can't be saved:** vLLM's KV cache lives in GPU memory, belongs to the running process, and can't be written to disk and reloaded in this setup.
- **What replaces it:** the useful part is the prefix cache for Atlas's long system prompts. It rebuilds on the first request after a restart, so the cost is roughly one slow first answer per workload.
- **What does carry Atlas's state, and was saved tonight:**
  - **KB vector index** (pgvector): `kb-index.pgdump` in the off-repo checkpoint. It also stays in its docker volume.
  - **GLPI database:** `glpi-db.sql.gz` in the checkpoint. It also stays in the `pov-glpi` volumes.
  - **Serving config** (ADR-026): it lives in `deploy/vllm/start-model.sh`, so a restart reproduces the same setup: MTP off, KV 24 GiB, max-num-seqs 32, xgrammar.
  - **All run records and judge files:** under `docs/RESULTS/runs/`, in git.
  - **Model weights:** already on disk and hash-verified (56/56). Nothing to save.

## 8. Resume steps for tomorrow

1. Read this file, then `docs/STATUS.md`. Check `git log -3` and `docker ps`.
2. If the box rebooted and `docker --gpus all` fails with CUDA error 999, regenerate the CDI file (`sudo nvidia-ctk cdi generate --output=/etc/cdi/nvidia.yaml`).
3. Nothing needs the GPU until the PM decides CP-4. Start Qwen only to demo Atlas or for approved Phase 5 work.
4. To demo: start Qwen (and probe it), then GLPI, then Atlas, using the table in §6. Then `python scripts/demo_glpi.py` (3 checks, $0).
5. After the PM's CP-4 decision: write CP-4.md, tag `cp-4`, and plan Phase 5 step 5.1 (router policy per workload, `LOCAL_ONLY` kill switch, egress redaction is already in place).
