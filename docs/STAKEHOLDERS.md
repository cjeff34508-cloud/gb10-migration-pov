# Stakeholders and RACI (simulated engagement)

The customer roles are simulated, so the PoV can be run and judged the way a real engagement would be. Each role has
a concrete question they need answered and an artefact they sign. The real approver for every checkpoint is the PM.

| Role | Person (simulated) | Their question | Signs off on | Artefact |
|---|---|---|---|---|
| **Executive sponsor** | CIO, Halcyon Freight | "Is this cheaper and safe enough to fund a rollout?" | Final recommendation | `READOUT.md` §1 |
| **Business owner** | Service Desk Manager | "Will my agents and employees get answers as good as today?" | S1–S7, S9 quality results | `RESULTS/` parity report |
| **Security** | CISO | "Does any PII leave the building? Can a ticket trick the bot into resetting MFA?" | Hard gates S8, S10, S11, S14 | Red-team report, egress audit |
| **Enterprise architect** | EA | "Does this fit our target state, or is it a science project?" | Architecture, ADRs | `ARCHITECTURE.md`, `DECISIONS.md` |
| **AI data specialist** | KB / data owner | "Is the knowledge pipeline maintainable, and are ACLs respected?" | Ingest pipeline, S11 | `data/DATASHEET.md`, ingest docs |
| **Finance** | FP&A partner | "What does it cost per month, cloud vs on-prem vs hybrid?" | S13 | Cost model |
| **Operations** | Platform SRE lead | "Can my team run it at 3 a.m.?" | S15, S16 | `RUNBOOK.md`, drill log |
| **Project manager** | **The PM (real)** | "Is each phase done, evidenced, and worth continuing?" | **Every checkpoint** | `checkpoints/CP-n.md` |
| **Engineer** | Claude Code | Builds, measures, documents | — | Everything above |

## RACI
| Activity | Eng | PM | Sponsor | Svc Desk | CISO | EA | Data | Finance | SRE |
|---|---|---|---|---|---|---|---|---|---|
| Charter and success measures | R | **A** | C | C | C | C | I | I | I |
| Synthetic data + KB pipeline | R | A | I | C | I | I | C | I | I |
| Build Atlas on Claude | R | A | I | C | I | C | I | I | I |
| Baseline + eval suites | R | A | I | C | C | I | C | I | I |
| Migration to GB10 | R | A | I | I | I | C | I | I | C |
| Hybrid routing + egress controls | R | A | I | I | **C** | C | I | I | I |
| Observability, alerts, runbook | R | A | I | I | I | I | I | I | **C** |
| Cost model | R | A | C | I | I | I | I | **C** | I |
| Readout + recommendation | R | **A** | **C** | C | C | C | I | C | I |

R = responsible · A = accountable · C = consulted · I = informed
