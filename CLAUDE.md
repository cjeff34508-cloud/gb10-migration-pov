# CLAUDE.md — Atlas: Cloud-to-GB10 Migration PoV

Context for an AI coding agent working in this repository. This repository is self-contained (ADR-001).

## Governance (non-negotiable)
- The user is the **project manager (PM)** and approves every checkpoint (CP), every GPU run and every paid API call.
  Stop at each CP and wait. Record approvals in `docs/checkpoints/CP-<n>.md`; tag `cp-<n>` from CP-2 onward.
- **No paid tokens for tests** (ADR-010). Claude is called only for baseline measurements, after the PM approves a written
  estimate (calls × tokens × price). Hard cap $50, warning $40. Gemini stays on the free tier (synthetic data only).
- Never print or commit secrets. Keys live in `~/.config/pov/` (`secrets.env`).

## Where things are
- Status and next step: `docs/PLAN.md` (top). Charter and measures: `docs/POV-CHARTER.md`. Decisions: `docs/DECISIONS.md`.
- World spec: `atlas/world.py` → `python scripts/render_world.py` regenerates `docs/HALCYON-WORLD.md` (a test checks drift).
- Data generator: `python -m atlas.gen plan|build-itsm|run|assemble|validate`. Dataset in `data/halcyon/` (committed).
- Knowledge pipeline (W6, CPU): `docker compose --env-file ~/.config/pov/secrets.env -f deploy/compose.yaml up -d pgvector`,
  then `python -m atlas.knowledge reindex|sync|watch|search|eval`; drills: `python scripts/measure_w6.py`.
  Fast full re-index (GPU, needs a free GPU and PM approval): `deploy/embed-gpu/start-bge-m3.sh` →
  `python scripts/compare_embedders.py` → `ATLAS_EMBEDDER=bge-m3-gpu python -m atlas.knowledge reindex --wipe` →
  `deploy/embed-gpu/stop-bge-m3.sh`.
  DB tests: `ATLAS_TEST_PG_DSN=postgresql://atlas:<pw>@127.0.0.1:5434/atlas_test pytest -q`.
- Mock ITSM + approvals (W3): `uvicorn --factory atlas.itsm.api:create_app --port 8704` and
  `uvicorn --factory atlas.itsm.approvals:create_app --port 8705` (both 127.0.0.1; need ATLAS_APPROVAL_SECRET).
- Atlas app (2.5): `deploy/atlas/start-atlas.sh` / `stop-atlas.sh` (ITSM :8704, approvals :8705, app :8700; needs
  ATLAS_SESSION_SECRET + ATLAS_APPROVER_KEY in secrets.env). Each chat turn is paid; the app runs under
  `ATLAS_RUN_CAP_USD` (default $0.25). Live demo: `python scripts/demo_2_5.py` (PM approval).
- Evaluation (3.x): `python -m atlas.eval estimate-baseline|run|judge|report|overlap-sheet` (paid commands need
  `--cap`); suites in `data/eval/` are FROZEN (tag `eval-freeze-1`); runs land in `docs/RESULTS/runs/`.
- Workers (2.6): `python -m atlas.workers triage poll|backlog|collect` and `incident summarise|batch|collect`; every
  paid command requires `--cap USD`. W4 baseline goes through Message Batches (ADR-017).
- Gateway: `atlas.gateway.gateway.Gateway().complete(LLMRequest(...))`; `python -m atlas.gateway estimate|status`.
  Any live call spends real money: PM approval of the written estimate first. Paid runs go through a `RunGuard`
  (per-run cap + halt-on-error, ADR-016) and record fixtures in `tests/fixtures/live/`; first run: `scripts/live_first_calls.py`.
  Validate tool/request shapes for free with `client.messages.count_tokens` before a paid run.
- Generation model (GPU, PM approval): `deploy/gen-model/start-nemotron.sh` / `stop-nemotron.sh` (127.0.0.1:8711).

## Box rules (Dell Pro Max GB10, 128 GB unified memory)
- One model on the GPU at a time; run `one-model-guard` and `mem-guard` before any model start (exit 75 = skip).
- GPU memory utilisation ≤ 0.6 with a pinned KV cache; watch MemAvailable and stop below 15 GiB.
- Containers use `restart: "no"`; nothing starts at boot.

## Checks before every commit
```bash
ruff check . && ruff format --check . && pytest -q && python -m atlas.gen validate
```
