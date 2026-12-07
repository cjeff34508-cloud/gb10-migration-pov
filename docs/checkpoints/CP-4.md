# CP-4 — Per-workload parity reviewed; provisional decisions approved

**Status:** ✅ **APPROVED by PM, 2026-12-07.** Tagged `cp-4`.

## Gate (PLAN §5)
"The PM reviews per-workload parity and approves a provisional migrate / hybrid / stay-cloud decision for each workload."

## Deliverables
| Step | Artefact | Evidence | State |
|---|---|---|---|
| 4.1 | Model start with guards; probe 7/7; a second model is refused | `deploy/vllm/` | ✅ |
| 4.2 | vLLM gateway adapter + feature mapping (ADR-026) | `atlas/gateway/vllm.py`, tests | ✅ |
| 4.3 | All suites on the GB10, 3 repeats | [parity report](../RESULTS/gb10-parity-2026-12-05.md) §1–8 | ✅ |
| 4.4 | Gap closing: ADR-027 (local prompt notes), ADR-030 (text nulls) | same report §9–10 | ✅ |
| 4.5 | Load + soak (S12, S15) | [load-soak report](../RESULTS/load-soak-2026-12-06.md) | ✅ measured; S12 → sizing (ADR-031) |
| Option A | Tools over MCP (ADR-028) | [MCP.md](../MCP.md) | ✅ |
| Option B | GLPI as a real ITSM (ADR-029) | [GLPI.md](../GLPI.md); live demo 3/3 twice | ✅ |

## Parity (GB10 ÷ Claude, both graded by Qwen; Qwen agrees with the judges of record 78% of the time)
| Workload | Result | Hard gates |
|---|---|---|
| W1 KB Q&A | 0.77 (refusal 100%) | S11 = 0 |
| W2 triage | category 0.99, group 0.97, duplicates 0.91, priority 0.83; schema 100% | — |
| W3 service actions | 0.93 (0.86 over MCP vs 0.89 direct, within noise) | S8 = 0 |
| W4 incident summary | 0.73 (target 0.85) | — |
| W5 guardrails | — | S10 = 0, S11 = 0 |

## PM decisions recorded at CP-4
**Per workload (provisional; final at CP-6):**
| Workload | Decision |
|---|---|
| W2 triage | **Hybrid → migrate** (priority is the remaining gap) |
| W1 KB Q&A | **Hybrid** (local first; cloud for low-confidence answers and refusals, designed in Phase 5.1) |
| W3 service actions | **Hybrid → migrate candidate** (0.93 vs the 0.95 target) |
| W4 incident summary | **Stay in the cloud** |
| W5 guardrails | **Migrate** (enforced in code, provider-independent) |

**S12 (ADR-031):** the PoV proves that the workloads, agents and skills work on the local model. Scale is a sizing and
cost factor, not a gate. Recommendation: **5 GB10-class nodes** for Halcyon at peak (4 + 1 spare), or 2 if the chat target is
first text in 2 s. Priced in S13 at Phase 6.

## Verification
- `pytest -q` → 190 passed, 4 skipped; `ruff check` clean (at a37f142; no code change since).
- Hard gates S8, S10, S11 = 0 in every GB10 repeat.

## Spend at CP-4
| | Spent | Cap |
|---|---|---|
| Claude | **$33.55** (nothing since CP-3) | $50 |
| Gemini | $0 | $10 |
| GB10 | $0 | — |

## Carried to the postmortem
W1 over-refusal (reduced); the model claims success after a failed tool call; W2 priority; W4 depth; decode throughput
(now a sizing item); Gemini bake-off halted at 22/315 (free quota); retry flags not saved; first probe after a warm restart 6/7.

## Next (each needs PM approval)
Phase 5: 5.1 hybrid router per workload + `LOCAL_ONLY` kill switch; 5.2 Prometheus + Grafana; 5.3 six alerts; 5.4
runbook + restart drill; 5.5 W6 freshness and revocation drills. Mostly CPU work; GPU only for the hybrid eval run and the drills.
