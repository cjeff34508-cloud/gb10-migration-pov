# W2 priority: local prompt note, dev-set test (2026-12-07, PM-approved, $0)

**Question:** the GB10 model's priority errors are almost all tickets set to P3 (step 5.1 §3). Does a short local-only
note that restates the existing priority rules fix that?

**Method:**
- **Data:** the W2 **dev** split only (100 tickets), which is never used for scoring.
- **Setup:** the GB10 model with LOCAL_ONLY on, two arms × two repeats. Script: `scripts/w2_priority_note_dev.py`. Runs: `runs/w2dev-{base,note}-r{1,2}`.
- **The note** adds nothing about any item; it restates `PRIORITY_RULES`:
  > P3 is only for ONE user who is blocked or degraded. A request, question, how-to or access request is P4, even when one person is waiting on it. If several users, a shift, a team or a site are affected, or the ticket is about shipping (labels, dispatch, loads), it is at least P2. Set the priority from these rules, not from how urgent the writer sounds.

## Result

| | Without note (r1 / r2) | With note (r1 / r2) |
|---|---|---|
| Priority accuracy | 0.50 / 0.51 | **0.67 / 0.62** |
| Priority macro-F1 | 0.52 / 0.56 | **0.68 / 0.65** |
| Category macro-F1 | 0.91 / 0.91 | 0.96 / 0.92 |
| Schema-valid | 100% | 100% |
| Tickets set to P3 (true: 19) | 64 / 66 | 47 / 54 |
| Main errors | P2→P3 24, P4→P3 23 | P2→P3 15–19, P4→P3 14–16 |

**Reading:**
- The note helps in both repeats, by about +14 points of accuracy, and doesn't hurt category.
- It doesn't close the gap. The model still over-uses P3 by 2.5–3×, so the P3 default is reduced, not removed.

**Update 2026-12-07: adopted by the PM at CP-5 as ADR-033 and confirmed on the test set ([report](w2-priority-note-test-2026-12-07.md)).** The options put to the PM were:
- (a) Adopt it as ADR-033 (local-only note, like ADR-027), then confirm on the frozen test set (3 repeats, GB10, $0) and report before/after.
- (b) Leave it out and record it in the postmortem as a partial fix.
