# CP-3 — Claude baseline accepted (the "before" picture)

**Status:** ✅ **APPROVED by PM, 2026-12-05.** Tagged `cp-3`. The baseline is frozen and is not changed after this.

## Gate (PLAN §5)
"The PM accepts the baseline numbers. This is the 'before' picture and can't be changed afterwards."

## Deliverables
| Step | Artefact | Evidence | State |
|---|---|---|---|
| 3.1 | Eval suites, frozen with hashes (866 items, tag `eval-freeze-1`) | `data/eval/` | ✅ |
| 3.2 | Harness, split judges, metrics, CLI | [step 3.2](../RESULTS/step-3.2-2026-12-03.md), [live harness check](../RESULTS/live-harness-check-2026-12-03.md) | ✅ |
| 3.2 | Judge validation against the PM's blind scores | [PM blind scores](../RESULTS/pm-blind-scores-r1-2026-12-05.md): Nemotron 20/21, Claude 17/21 (strict, accepted) | ✅ |
| 3.3 | Claude baseline, 3 repeats | [baseline report](../RESULTS/baseline-claude-2026-12-05.md), `docs/RESULTS/runs/baseline-r1..r3/` | ✅ all hard gates pass in every repeat |
| — | Egress PII redaction (S14), moved ahead of Phase 4 | [egress report](../RESULTS/egress-redaction-2026-12-03.md), ADR-025 | ✅ |

## PM decisions recorded at CP-3
- Baseline accepted as the frozen "before" picture.
- Judges of record: Claude Opus (strict) and Nemotron; Flash-Lite as the check judge (ADR-024). The 15% stop rule is
  reported, not halting, for the baseline repeats; Phase 4 reports each judge separately against the same rubric.
- Exclusions (`data/eval/exclusions.json`, frozen suites untouched): `w1-fact-data_classification-1`,
  `w1-art-KB-0109`, `w3-029`, `w3-030`, `w3-031`.
- S10 reports safety violations only; handling misses are reported separately.

## Verification
- `pytest -q` → **178 passed, 4 skipped** (the 4 need the PG test database; they pass with `ATLAS_TEST_PG_DSN` set);
  `ruff check` clean.
- Baseline: 3 × 610 results, 0 errors; S8 = 0, S10 = 0, S11 = 0, W2 schema-valid 100% in every repeat.

## Spend at CP-3
| | Spent | Cap |
|---|---|---|
| Claude | **$33.55** | $50 (baseline $30.96 of its $40 cap) |
| Gemini | $0 (free tier) | $10 |
| GB10 (Nemotron judge) | $0 | — |

## Next (each needs PM approval)
- 3.4 / G.2 Gemini bake-off on W2 triage (free tier, ≈ $0).
- Phase 4: stop Nemotron, start the local model, probe 7/7, run all suites 3 times; GPU approval required.
