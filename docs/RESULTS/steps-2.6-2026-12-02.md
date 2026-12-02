# Step 2.6 — W2 triage worker and W4 incident summariser (2026-12-02)

**Built and tested at $0** (mocked Claude incl. the Message Batches endpoints, in-process ITSM). The plan's
verification for 2.6 (a 50-ticket batch returns schema-valid JSON; one 60K-token incident summarised) was already met
live on 2026-12-02 with **the same prompts** ([first live run](live-first-calls-2026-12-02.md): 50/50 valid; INC-260022
8/8 gold events). A small live check of the new worker plumbing is proposed below and **not yet run**.

## What was built
| Part | Where | What it does |
|---|---|---|
| Triage poller | `atlas/workers/triage.py` `poll_once` / `poll_forever` | Every 5 min: untriaged tickets created after the watermark → Haiku, structured → `PUT /tickets/{id}/triage` |
| Triage backlog | `submit_backlog` / `collect` | Older untriaged tickets → one Message Batch (−50%); results written on collection; batch state in `logs/workers/` |
| Write rules | `apply` | Category/subcategory/group checked against the taxonomy before writing; mismatch, ITSM rejection or invalid reply → note "left for the service desk", nothing guessed; injection → triaged normally + a warning note |
| Duplicate detection | `triage_system(open_incidents)` | Historical incident windows **plus currently open incidents from the ITSM**; the prompt is byte-identical to the live run when none are open |
| Incident summariser | `atlas/workers/incident.py` | Interactive (Opus, effort high, streamed) and **batch baseline** (ADR-017); summaries to `logs/incidents/`; `score` = deterministic part of S9 (gold events ±3 min, sites) |
| CLI | `python -m atlas.workers …` | Every paid command **requires `--cap`** and runs under a RunGuard with halt-on-first-refusal |

## Verification ($0)
| Check | Result |
|---|---|
| `tests/test_workers.py` (9) | ✅ poller triages only new tickets, writes the ITSM, flags injection; open incidents reach the prompt; inconsistent pair left for a person; invalid reply never written and **halts the run before the next ticket**; backlog batch submit → collect writes 3/3; bundle sections; scorer; Opus streamed interactive summary saved; W4 baseline batch (no `stream` in batch params); CLI refuses to run without `--cap` |
| Full suite | ✅ **126 passed**, ruff clean, dataset validate OK |

## Proposed live check (needs PM approval)
| Item | Model | Calls | Estimate |
|---|---|---|---|
| Poller: 3 new tickets through the ITSM (one with injection text) | Haiku 5.5 | 3 | $0.002 |
| Backlog: 20 seed tickets via Message Batches | Haiku 5.5 | 20 | $0.002 |
| W4 **batch** path on the smallest bundle (INC-260026, ~20K sized → ~45K Opus tokens) | Opus 5.5 | 1 | $0.09 |
| **Total** | | 24 | **≈ $0.10** (cap $0.50) |
Chosen to be judicious: the interactive W4 path and a 50-ticket batch are already proven live; this checks only what is
new (ITSM writes, the poller, the Opus batch path ADR-017 relies on) on the cheapest inputs.
