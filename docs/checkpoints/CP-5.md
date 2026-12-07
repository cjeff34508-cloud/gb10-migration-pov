# CP-5 — Production readiness (hybrid, observability, operations)

**Status:** ✅ **APPROVED by the PM, 2026-12-07.** Tagged `cp-5`.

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

## PM decisions (2026-12-07)
1. **CP-5 approved.**
2. **W2 priority note adopted (ADR-033)**, then confirmed on the test set at $0. Priority went from 0.83 to **1.01 of
   Claude**; S10 = 0 in 3/3 repeats ([report](../RESULTS/w2-priority-note-test-2026-12-07.md)). W2 priority is no
   longer a gap. Finding for the readout: hybrid W2 (0.98) is now below local alone (1.01).
3. **Run guard: yes (ADR-034).** The app's guard counts only paid calls. A local-model outage no longer halts chat.
   The live app was restarted on the new code, and `/api/run` shows `"counts": "paid"`.
4. **Alert tuning: yes (ADR-035).** AtlasFirstTokenSlow now reads the gateway's chat (W1) first-token histogram and
   needs at least 0.1 chats/s. In the drill, the users' own p95 was 1.72–1.86 s, under target; the model-wide metric
   that fired also counted batch and agent traffic. promtool tests pass; live Prometheus is reloaded.

Tests: 209 passed, 4 skipped. Spend unchanged: Claude **$34.18** of $50; every run in this round was $0.
