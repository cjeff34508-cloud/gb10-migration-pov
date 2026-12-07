# CP-5 — Production readiness (hybrid, observability, operations)

**Status:** ⏳ **PREPARED, awaiting PM approval** (2026-12-07). Not tagged.

## Gate (PLAN §5)
"The PM approves production readiness."

## Evidence
- **The Phase 5 report:** [phase5-2026-12-07.md](../RESULTS/phase5-2026-12-07.md).
- **Targets met:** S14, S15, S16, S19, S20 and S23, plus hybrid quality: W1 0.94/0.89, W3 1.02/1.00, W4 1.00 (replay/live).
- **Not met:** W2 priority, 0.83.

## Decisions for the PM
1. **Approve CP-5** as production-ready for the hybrid design (W2 priority stays a known gap).
2. **W2 priority note:** (a) adopt as ADR-033 and confirm on the test set at $0, or (b) postmortem only.
3. **Run-guard semantics (finding 2):** count only paid-call errors toward the app's halt in production, yes or no.
4. **Alert tuning (finding 4):** add a minimum-traffic condition to AtlasFirstTokenSlow, yes or no.

## Spend at CP-5 (prepared)

| | Spent | Cap |
|---|---|---|
| Claude | **$34.18** (+$0.63 in Phase 5) | $50 |
| Gemini | free tier | $10 |
