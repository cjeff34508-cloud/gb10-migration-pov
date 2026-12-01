# Atlas: Cloud-to-GB10 Migration PoV

> **Work in progress.** CP-0 and CP-1 approved; Phase 2 under way (synthetic dataset built). See [`docs/PLAN.md`](docs/PLAN.md) for status.

A proof-of-value that builds a realistic multi-workload AI system on the Claude API, then migrates it workload by workload
to a desk-side **Dell Pro Max GB10**, proving quality parity, cost, latency and governance with evidence.

- **The system:** "Atlas", the IT copilot of a simulated logistics company. It does cited Q&A, batch ticket triage, agentic actions with
  human approval, long-context incident summaries, a knowledge pipeline, and guardrails against prompt injection and data leaks.
- **The migration:** three Claude tiers (Haiku / Sonnet / Opus) → one local model on vLLM, behind a gateway that maps every
  Claude feature (caching, batch, structured output, tools, thinking) to its local equivalent. Gemini joins as a second cloud vendor on ticket triage.
- **The outcome:** one decision per workload (migrate / hybrid / stay-cloud), backed by frozen evals, a load test, a runbook drill and a cost model.

| Start here | |
|---|---|
| [`docs/POV-CHARTER.md`](docs/POV-CHARTER.md) | Problem, scope, success measures, budget |
| [`docs/PLAN.md`](docs/PLAN.md) | Phases, checkpoints, status |
| [`docs/DECISIONS.md`](docs/DECISIONS.md) | Architecture decision records |
| [`docs/HALCYON-WORLD.md`](docs/HALCYON-WORLD.md) · [`data/DATASHEET.md`](data/DATASHEET.md) | The simulated company and its synthetic dataset |
| [`docs/checkpoints/`](docs/checkpoints/) | PM approval records |

```bash
python -m pip install -r requirements-dev.txt
pytest -q                      # no network, no paid APIs (ADR-010)
python -m atlas.gen validate   # dataset checks against the charter targets
```

All company names and data are fictional and synthetic.
