# CP-6 — Project acceptance (readout and handoff)

**Status:** ✅ **ACCEPTED by the PM, 2026-12-07.** Tagged `cp-6`. The PoV is complete.

## Gate (PLAN §5)
"The PM accepts the project; the repo goes public only by a separate PM decision."

## Deliverables
| Step | Artefact | Verification | State |
|---|---|---|---|
| 6.1 | [Cost model S13](../RESULTS/cost-model-2026-12-07.md), `scripts/cost_model.py`, [measured power](../RESULTS/power-2026-12-07.json) | Every input traces to a result file; the script re-derives it | ✅ |
| 6.2 | [READOUT.md](../READOUT.md): one decision per workload, cost, hardware, two vendors (G.4), risks, next steps; [POSTMORTEM.md](../POSTMORTEM.md) | PM review | ⏳ PM |
| 6.3 | [DEMO-20MIN.md](../DEMO-20MIN.md) + [recorded walkthrough](../RESULTS/walkthrough-2026-12-07/) | PM dry run | ⏳ PM |
| 6.4 | [README](../../README.md) with quickstart | Fresh clone as `pov` → quickstart works | ✅ (see below) |

## Findings in Phase 6 that change earlier messages
1. **The cloud bill measures about $1,027 a month, not the charter's illustrative $2,240.** The Phase 5 claim of "about
   84% below all-Claude" compared measured with illustrative. Measured with measured, hybrid cloud spend is 57–67%
   lower, before hardware.
2. **The 5-node recommendation (ADR-031) costs more over 3 years than staying on Claude:** $59–63K against $37K.
   2 nodes cost $31K. The readout recommends a 2-node pilot, and 5 only if the 8-second full-answer target is required.
3. **W3 claims privileged actions it never filed** (9 of 10 MFA requests in the demo wording, local-only). Nothing
   unsafe runs, but W3 must not run local-only until a code check exists (postmortem #2).
4. **Under the charter's 70%-local rule, W1 and W3 are stay-cloud at live escalation rates** (62–65% local). The readout
   proposes hybrid, conditional on a pilot exit criterion.

## Decisions for the PM
1. **Accept the project (CP-6)**, or send back items in the readout, demo or postmortem.
2. **Final workload decisions:** W2 migrate; W1 and W3 hybrid, conditional (or stay-cloud by the letter of the rule);
   W4 stay on Claude; W5 migrate.
3. **W2 router:** remove the high-priority escalation (hybrid 0.98 < local 1.01), so W2 runs fully local. This would
   be ADR-036, a one-line change; it is not made.
4. **Hardware recommendation:** a 2-node pilot (cheaper than Claude), or keep ADR-031's 5 nodes (8-second answers,
   $59–63K).
5. **Demo dry run:** in $0 local-only mode, or with the paid hybrid segment (§3b, estimate < $0.10, cap $0.25).
6. **Public repo:** a separate decision; the repo stays private.

## Verification
- `pytest -q`: 209 passed, 4 skipped; ruff clean.
- **Fresh clone as `pov`, following the README quickstart** (2026-12-07, at 85f85b0, then the fix):
  - **The first attempt failed:** 9 test modules couldn't import, because `requirements-dev.txt` lacked `mcp`,
    `prometheus_client` and `uvicorn` (added to the runtime in Phases 4–5). **CI installs the same file, so CI has
    likely been failing since the MCP option (ADR-028).** Not checked: there is no `gh` access as `pov`.
  - **After adding the three pins:** the fresh clone gives 209 passed, 4 skipped; ruff clean; `atlas.gen validate` OK;
    `cost_model.py` reproduces the committed figures. The clone was deleted afterwards.

## Spend at CP-6 (prepared)
| | Spent | Cap |
|---|---|---|
| Claude | **$34.18** (nothing in Phase 6) | $50 |
| Gemini | free tier | $10 |
| GB10 | $0 (power measured: 37 W GPU draw at peak) | — |

## PM decisions (2026-12-07)
1. **CP-6 accepted.** The workload decisions are accepted as proposed: W2 migrate; W1 and W3 hybrid, conditional on
   the pilot; W4 stay on Claude; W5 migrate.
2. **W2 high-priority escalation removed (ADR-036).** Replay: W2 escalation 0%, and hybrid W2 = local (priority 1.01
   of Claude). Tests pass (209 passed, 4 skipped).
3. **Hardware: 2-node pilot (ADR-037).** 5 nodes become the scale-up step if the 8-second target is needed.
4. **Not decided:** the demo dry-run mode (the default is $0 local-only; the paid hybrid segment still needs approval).
5. **Public repo (PM, 2026-12-08): public.** Pre-publication check: a full-history gitleaks scan found 3 hits, all
   false positives (judge text quoting "Ctrl+Shift+Esc"), now listed in `.gitleaksignore`; no provider key pattern
   occurs in any commit.

Spend at close: Claude **$34.18** of $50; Gemini free tier; GB10 $0.
