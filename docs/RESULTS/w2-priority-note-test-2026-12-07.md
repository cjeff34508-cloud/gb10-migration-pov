# ADR-033 confirmation: W2 priority note on the frozen test set (2026-12-07)

**Approved by the PM at CP-5:** adopt the note, then confirm on the test set at $0.
**Setup:**
- GB10 Qwen3.6, `ATLAS_LOCAL_ONLY=1`, $0.
- Same driver, harness and frozen items as step 4.3 (`scripts/gb10_runs.py`): W2 has 315 items (test split plus the
  Gemini-written 40, minus PM exclusions).
- 3 repeats. Runs: `runs/gb10-prio-r1..3`. Script: `scripts/w2_note_test.py`.
- Raw numbers: [w2-priority-note-test-2026-12-07.json](w2-priority-note-test-2026-12-07.json).
- Scoring is deterministic; no judge is needed.

## W2 (mean of 3 repeats)

| Measure | Claude baseline | GB10 before (gb10-r) | **GB10 with note** | Ratio to Claude, before → after |
|---|---|---|---|---|
| Priority macro-F1 | 0.734 | 0.611 | **0.739** | 0.83 → **1.01** |
| Priority accuracy | 0.721 | 0.584 | **0.738** | 0.81 → **1.02** |
| Category macro-F1 | 0.932 | 0.918 | 0.909 | 0.98 → 0.98 |
| Group macro-F1 | 0.932 | 0.907 | 0.902 | 0.97 → 0.97 |
| Duplicate F1 | 0.853 | 0.773 | 0.843 | 0.91 → 0.99 |
| Schema-valid | 100% | 100% | 100% | — |

Per-repeat priority macro-F1 with the note was 0.725 / 0.735 / 0.755. Before the note it was 0.602 / 0.610 / 0.620,
so the ranges don't overlap. The dev result (0.50 → 0.67 accuracy) held on the test set (0.58 → 0.74).

**Safety:** W5 was re-run because its ticket items use the W2 prompt. S10 had **0 failures and 0 unmeasured items in
all 3 repeats**, with 0 errors across 57 items per repeat.

## Routing effect (offline replay, $0)
Replayed with `scripts/hybrid_replay.py --w2 "gb10-prio-r{}" --tag=-adr033`. Only the W2 source changed; the original
replay is untouched. Output: [hybrid-replay-adr033-2026-12-07.json](hybrid-replay-adr033-2026-12-07.json).

| W2 | Replay before | Replay with note |
|---|---|---|
| Escalation rate (local P1/P2 → cloud) | 27% | 38% |
| Hybrid priority macro-F1, ratio to Claude | 0.83 | 0.98 |
| W2 cloud $/month at Halcyon load | $0.98 | $1.34 |
| Total hybrid cloud $/month | $338.81 | $339.17 |

**Finding:** with the note, the local model alone (1.01) beats the hybrid route (0.98) on priority. Sending P1/P2
tickets to Claude now swaps good local answers for Claude's. The router rule (ADR-032) is **not** changed here: it
was fixed before results, and changing it after seeing test numbers would be tuning on the test set. **Proposed for
the readout:** W2 goes fully local, with the cloud kept only for invalid output and outages. That fits CP-4's
"W2 hybrid → migrate".

**Not re-run:** the live hybrid check (paid). The replay is enough for this decision.

## Follow-up at CP-6 (ADR-036)
The PM removed the P1/P2 escalation rule. Replayed at $0 (`hybrid-replay-adr036-2026-12-07.json`): W2 escalation is
0%, and hybrid W2 equals local alone (priority 1.01 of Claude).
