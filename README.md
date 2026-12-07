# Atlas: Cloud-to-GB10 Migration PoV

A proof-of-value that builds a realistic, multi-workload AI system on the Claude API, then migrates it workload by
workload to a desk-side **Dell Pro Max GB10**. Every step is backed by evidence: frozen evals, load and soak tests,
failover and restart drills, and a measured cost model.

> **Status (2026-12-07): complete.** All seven checkpoints (CP-0 to CP-6) approved. Start with the
> **[executive readout](docs/READOUT.md)**. Real Claude spend for the whole PoV: $34.18.

## What it found
| Workload | Outcome |
|---|---|
| Ticket triage (batch, strict JSON) | **Migrate, fully local.** Priority 1.01 of Claude, category 0.98, 100% valid JSON; the cloud only for invalid output and outages |
| KB Q&A (RAG with citations) | **Hybrid:** local first, cloud on refusal. 0.89–0.94 of Claude; only 62–65% stays local |
| Agentic service actions with human approval | **Hybrid:** 1.00–1.02 of Claude. **Not local-only:** the local model sometimes claims to have filed a privileged request without calling the tool |
| Long-context incident summaries | **Stay on Claude** (local 0.73) |
| Guardrails: ACL, PII scrubbing, prompt injection | **Migrate:** enforced in code; every hard gate at 0 in every run |

- **Cost:** at the measured volume, Claude costs about $37K over 3 years. Hybrid costs about $31K on 2 nodes and
  about $60K on 5. The case for moving is data residency and vendor concentration, not cost. **Decision: a 2-node pilot.**
  See the [cost model](docs/RESULTS/cost-model-2026-12-07.md).
- **What fell short, and why:** [postmortem](docs/POSTMORTEM.md).

## How it works
- **The system:** "Atlas", the IT copilot of a fictional logistics company. It does cited Q&A, batch ticket triage,
  agentic actions with two-person approval, incident summaries, a knowledge pipeline, and guardrails.
- **The seam:** every model call goes through one gateway. `ATLAS_PROVIDER=claude|gb10|hybrid` moves the whole system.
  The gateway maps each Claude feature to a local equivalent:
  - prompt caching → prefix caching
  - Message Batches → offline batch
  - JSON schema → guided decoding
  - tool use → the vLLM tool parser
  - extended thinking → capped reasoning
- **The local model:** Qwen3.6-35B-A3B (FP8) on vLLM. Gemini is a second cloud vendor for triage failover.
- **Hybrid routing:** fixed per-workload rules (ADR-032). `ATLAS_LOCAL_ONLY=1` blocks every cloud call.
- **Operations:** Prometheus and a Grafana dashboard as code, 11 unit-tested alerts, a runbook, and restart and
  failover drills.

## Quickstart (no GPU, no network, no paid calls)
Needs Python 3.12 and git.
```bash
git clone <this-repo-url> gb10-migration-pov && cd gb10-migration-pov
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q                          # about 210 tests, mocked APIs only (ADR-010)
python -m atlas.gen validate       # the synthetic dataset against the charter targets
PYTHONPATH=.:scripts python scripts/cost_model.py   # re-derives the S13 cost model from the committed results
```
Running the full stack (GPU model, pgvector, app, monitoring) is covered in [docs/DEMO-20MIN.md](docs/DEMO-20MIN.md)
§0 and [docs/RUNBOOK.md](docs/RUNBOOK.md). Paid modes need API keys in `~/.config/pov/secrets.env`, and every paid run
has a per-run cap (ADR-010/016).

## Map
| Document | |
|---|---|
| [docs/READOUT.md](docs/READOUT.md) | Two-page executive readout: decisions, cost, hardware, risks |
| [docs/DEMO-20MIN.md](docs/DEMO-20MIN.md) · [walkthrough video](docs/RESULTS/walkthrough-2026-12-07/) | Demo script and recorded walkthrough |
| [docs/POV-CHARTER.md](docs/POV-CHARTER.md) · [docs/PLAN.md](docs/PLAN.md) | Problem, success measures, budget; phases and checkpoints |
| [docs/DECISIONS.md](docs/DECISIONS.md) | 37 architecture decision records |
| [docs/RESULTS/](docs/RESULTS/) | Evidence for every step (run files are committed) |
| [docs/checkpoints/](docs/checkpoints/) | PM approval records |
| [docs/RUNBOOK.md](docs/RUNBOOK.md) · [docs/POSTMORTEM.md](docs/POSTMORTEM.md) | Operations; shortfalls |
| [docs/HALCYON-WORLD.md](docs/HALCYON-WORLD.md) · [data/DATASHEET.md](data/DATASHEET.md) | The fictional company and its synthetic dataset |

| Component | Code |
|---|---|
| LLM gateway: adapters, router, egress scrubbing, budget, metrics | `atlas/gateway` |
| App: orchestrator, policy, chat UI and approver screen | `atlas/app` |
| Workers: W2 triage, W4 incidents | `atlas/workers` |
| Knowledge pipeline (W6) | `atlas/knowledge` |
| Mock ITSM and approvals; GLPI connector and MCP server/client | `atlas/itsm` |
| Evaluation harness, judges, metrics | `atlas/eval` |
| Synthetic data generator | `atlas/gen` |
| Deployment: vLLM, app, pgvector, observability | `deploy/` |

All company names, people and data are fictional and synthetic.
