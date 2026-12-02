# Atlas: Cloud-to-GB10 Migration PoV

> **Work in progress (2026-12-02).** CP-0 and CP-1 approved; dataset, knowledge pipeline, mock ITSM with approvals, LLM
> gateway and the Atlas app (step 2.5) built; first live Claude calls passed on all four workloads ($0.61). Next: the live end-to-end demo. Current status: [`docs/STATUS.md`](docs/STATUS.md).

A proof-of-value that builds a realistic multi-workload AI system on the Claude API, then migrates it workload by workload
to a desk-side **Dell Pro Max GB10**, proving quality parity, cost, latency and governance with evidence.

- **The system:** "Atlas", the IT copilot of a simulated logistics company. It does cited Q&A, batch ticket triage, agentic actions with
  human approval, long-context incident summaries, a knowledge pipeline, and guardrails against prompt injection and data leaks.
- **The migration:** three Claude tiers (Haiku / Sonnet / Opus) → one local model on vLLM, behind a gateway that maps every
  Claude feature (caching, batch, structured output, tools, thinking) to its local equivalent. Gemini joins as a second cloud vendor on ticket triage.
- **The outcome:** one decision per workload (migrate / hybrid / stay-cloud), backed by frozen evals, a load test, a runbook drill and a cost model.

| Start here | |
|---|---|
| [`docs/STATUS.md`](docs/STATUS.md) | Where the project stands, gaps, next step |
| [`docs/POV-CHARTER.md`](docs/POV-CHARTER.md) | Problem, scope, success measures, budget |
| [`docs/PLAN.md`](docs/PLAN.md) | Phases, checkpoints, status |
| [`docs/DECISIONS.md`](docs/DECISIONS.md) | Architecture decision records |
| [`docs/HALCYON-WORLD.md`](docs/HALCYON-WORLD.md) · [`data/DATASHEET.md`](data/DATASHEET.md) | The simulated company and its synthetic dataset |
| [`docs/EVAL-SUITES.md`](docs/EVAL-SUITES.md) | The evaluation suites (Phase 3) |
| [`docs/RESULTS/`](docs/RESULTS/) | Evidence for every step |
| [`docs/checkpoints/`](docs/checkpoints/) | PM approval records and stop points |

```bash
python -m pip install -r requirements-dev.txt
pytest -q                      # no network, no paid APIs (ADR-010)
python -m atlas.gen validate   # dataset checks against the charter targets
```

| Component | Code | Run |
|---|---|---|
| Synthetic data generator | `atlas/gen` | `python -m atlas.gen plan\|run\|validate` |
| Knowledge pipeline (W6) | `atlas/knowledge` | `python -m atlas.knowledge reindex\|search\|eval` (pgvector via `deploy/compose.yaml`) |
| Mock ITSM + approvals (W3) | `atlas/itsm` | `uvicorn --factory atlas.itsm.api:create_app --port 8704` / `atlas.itsm.approvals:create_app --port 8705` |
| LLM Gateway | `atlas/gateway` | `python -m atlas.gateway estimate\|status` |
| Workers: W2 triage (poller + batch), W4 incidents | `atlas/workers` | `python -m atlas.workers triage poll --cap 0.05` (paid commands need `--cap`) |
| Atlas app: orchestrator, W5 policy, chat UI + approver screen | `atlas/app` | `deploy/atlas/start-atlas.sh` → http://127.0.0.1:8700 (each chat turn is a paid call) |
| Migration contract | `atlas/config.py` | `ATLAS_PROVIDER=claude\|gb10\|hybrid`, `ATLAS_LOCAL_ONLY=1` |

All company names and data are fictional and synthetic.
