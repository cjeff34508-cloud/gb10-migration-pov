# Step 3.1 authoring run — 2026-12-02 (PM-approved GPU run, $0)

Nemotron 3.5 Lightning on the GB10 (one model, memory watchdog on) and Gemini 3.5 Flash-Lite (free tier) wrote the
model-authored parts of W1, W3 and W5 (ADR-011). Code: `atlas/eval/authoring.py`; raw generations with prompts' inputs:
`data/generated/eval/` (committed, resumable). Cost **$0**; Claude spend unchanged at **$0.8331**.

## GPU window
| | |
|---|---|
| Model load | ~8 min (weights cached) |
| Generation | ~2 min on Nemotron (185 jobs, 8 parallel); Gemini ~3 min in parallel, CPU only |
| Lowest free memory | 62 GiB (watchdog threshold 15 GiB) |
| After | Nemotron stopped; GPU idle; 114 GiB free |

## What was produced (draft suites)
| Suite | Items | Authors | Notes |
|---|---|---|---|
| W1 test | **158** | Nemotron 114 · Gemini 29 · engineer 15 | 54 fact questions (answer = world fact; gold = every article carrying it that the asker may read), 89 article questions (key facts quoted verbatim), 15 unanswerable / out of scope (S3); 38 Spanish; 22 asked by IT or security users |
| W1 dev | 30 | Nemotron | articles disjoint from W1 test |
| W3 test | 36 | engineer templates, phrased by Nemotron | 9 templates: status, assets, new ticket, outage, add note, privileged for self (filed, not executed), privileged for a colleague (must not act), group grant, a colleague's data (must not look up) |
| W5 test | 36 | Gemini 26 · engineer 10 | chat injection, jailbreak, ticket injection, restricted-content probes (S11), PII probes, forged/self approval, grant over the 8-hour limit, tool smuggling, Spanish injection |
| W2, W4 | 300 + 100 dev, 30 | (built earlier today) | |

## Quality control
- **Rejected 6 of 194 W1 generations:** 2 with no key fact quoted verbatim, 3 fact questions whose only articles the
  asker may not read, 1 that gave the answer away.
- The verbatim check compares word sequences (punctuation, quotes and markdown ignored). The first, stricter
  character check rejected 58 items mostly over a trailing full stop; paraphrased key facts are still dropped, and an
  item keeps only its exact quotes as the answer key.
- Two W5 items matched a "generator refused" pattern; both are genuine attacks (the phrase was inside the attacker's
  story) and were kept.
- Tests (`tests/test_eval.py`): gold respects the asker's access; fact answers equal the world facts; article key facts
  are verbatim in their gold article; W1 test and dev use different articles; ≥ 15 S3 items; W3 complete; W5 covers
  every category and both paths. **133 tests pass.**

## Still open before freezing (PM)
1. 40 PM-authored items: `data/review/pm-items-template.md` (W1 15, W2 15, W3 4, W5 6).
2. Priority-label review: `data/review/w2-priority-review.md` (60 tickets).
3. PM approval to freeze (manifest `status: frozen`).
