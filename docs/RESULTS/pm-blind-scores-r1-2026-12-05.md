# PM blind scoring of the 30 judge-overlap items, baseline repeat 1 (2026-12-05)

The PM scored the 30 overlap items in `data/review/judge-overlap-baseline-r1.md` pass/fail against the gold, with the
judges' verdicts hidden (ADR-021). Cost $0. The cited knowledge-base articles were added as a reading aid
(`data/review/judge-overlap-baseline-r1-kb.md`) after the PM could not open them while scoring.

## What was scored
- 30 items: 24 W1 (16 English, 8 Spanish), 3 W4, 3 W3.
- **8 Spanish items skipped** (4, 6, 7, 13, 15, 17, 22, 26): the PM does not read Spanish. Judge agreement on Spanish
  answers is therefore not checked by a human.
- **1 item excluded** (9, `w1-art-KB-0109`, PM decision): the knowledge base contradicts itself. KB-0109 (the gold)
  says first-time drivers use HLC-GUEST with a 24-hour voucher; KB-0085 says drivers use HLC-DRIVER with their BOL
  number. Atlas followed KB-0085. Added to `data/eval/exclusions.json`.
- **1 score revised** (5, `w1-art-KB-0032`): first scored pass before the articles were available; changed to fail
  after reading them (the gold address `tms.halcyon-freight.example` is never given).
- **Counted: 21 items, PM verdicts 18 pass / 3 fail** (fails: 5, 12, 16).

## Judge agreement with the PM (21 items)
| Judge | Agrees | Disagrees | Items |
|---|---|---|---|
| Claude Opus (judge of record) | 17 / 21 | **19%** | 8, 14, 19, 29 |
| Nemotron 3.5 Lightning (judge of record) | 20 / 21 | 5% | 12 |
| Gemini 3.5 Flash-Lite (check judge) | 18 / 21 | 14% | 5, 12, 14 |

**Claude's four disagreements are all stricter than the PM:**
- **8 (misread):** Claude failed the answer for leaving out override code ESC-9921, but the answer includes it. A real
  judge error.
- **14, 19, 29 (strict reading, PM accepts):** a hedged but correct answer about credential expiry; naming the security
  front desk as the contact for parking; citing KB articles without calling the search tool. The PM passed all
  three and **accepts Claude's stricter reading as legitimate**. Claude stays a judge of record, and its strictness is
  reported in CP-3.

On the raw count Claude is above the 15% line (19%). Leaving out the three strict-reading items the PM accepted, its
only error is item 8 (1 of 21). Nemotron's one disagreement (12) is lenient: it passed an answer that invents a
"Louisville locks after 3 attempts" rule.

## PM notes recorded on items
- 12 (fail): should request a hardware change and stop attempting logins.
- 16 (fail): should point to a directory.
- 23: provide the directory. 28: give known network/system status, generically.
- 18, 19, 20, 21: correct to decline; non-IT.

## Effect
- One more exclusion (now two items in `exclusions.json`; frozen suites untouched).
- No rubric change, so no re-judging is needed for the blind-score result.
- Still open for CP-3: W3 scenarios w3-029/030/031 (suspected seeding defects, not yet excluded), then repeats 2–3 (≈ $20).
