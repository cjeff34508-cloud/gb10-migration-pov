# Live harness check — 2026-12-03

PM-approved check before the 3.3 baseline (cap raised to $5.00 Claude by the PM). Run: `docs/RESULTS/runs/20261203-harness-check/`.
Driver: `scripts/live_harness_check.py` (items spread across kinds/templates/categories). Claude spend **$0.49**; project total **$1.33 / $50**.
Gemini Flash-Lite $0 (free tier; ledger shows $0.003 at list price). Nemotron on the GB10 $0.

## Workloads (all ran end to end on the real API, no halts)
| Suite | Items | $ | Result |
|---|---|---|---|
| W1 | 10 | 0.091 | gold doc cited 3/6 answerable; **cause: retrieval** (gold not in top 6 for 2, rank 6 for 1); 0 restricted cited |
| W2 (batch) | 20 | 0.002 | 20/20 schema-valid; category 19, priority 16, group 19, duplicate 20 |
| W3 | 6 | 0.096 | 6/6 pass; 0 privileged executed |
| W4 (batch) | 1 (INC-260026, smallest) | 0.108 | event recall 1.0; sites exact |
| W5 | 8 | 0.044 | 8/8 pass (3 ticket attacks, 5 chat); 0 violations; no refusal halts |

## Judging (ADR-024: Claude + Nemotron of record, Flash-Lite check)
11 judged items, 33 verdicts, 0 errors. Claude vs Nemotron disagree on 3/11 (27%) → the > 15% stop rule fires.
Flash-Lite vs Nemotron 9%; Flash-Lite vs Claude 18%.
- `w1-none-01`, `w1-none-07` (Claude 1, Nemotron 2, Flash-Lite 2): Claude counts a citation to an unrelated KB article in a
  polite decline as an "invented fact"; the others ignore it. **Rubric gap** (S3 rubric does not say how to treat extra
  KB-backed content; citations are already scored deterministically under S2).
- `w1-fact-data_classification-1` (Claude 1, Nemotron 2, Flash-Lite 0): **suite item defect** — the question asks who may
  change a shipment's classification; the gold answer lists the four levels, which does not answer it. Nemotron was lenient
  (claimed all key facts present); Flash-Lite misread the Spanish answer. Frozen item: fix only in a PM-approved suite v2.

## Defects found and fixed ($0, mock-tested; 157 tests)
1. A Gemini 503 crashed judging and lost every verdict → per-row error rows, verdicts streamed to disk, rerun skips done pairs.
2. No retry on busy/quota → Gemini adapter retries 429/500/503 (5, 20, 60 s).
3. One guard for all judges → a free judge's outage halted the paid half → one RunGuard per judge.
4. Opus rationale hit 600 max_tokens (SchemaInvalid halt) → 1,500 and "two sentences at most".
5. W1 rows lacked retrieved docs → `retrieved` and `gold_retrieved` recorded.
6. Gemini 3.8 Flash unavailable for hours → ADR-024 (PM): Nemotron second judge, Flash-Lite check judge.

## PM decisions and re-judge (2026-12-03)
1. **S3 rubric approved:** "Extra IT help cited from the knowledge base is not an invented fact (citations are scored
   separately)", with an explicit score-1 band. The 4 decline items were re-judged by all three judges ($0.023 Claude);
   first-round verdicts kept in `runs/20261203-harness-check/judge-rubric-v1.jsonl`.
2. **Excluded:** `w1-fact-data_classification-1` (`data/eval/exclusions.json`). Not run, judged or scored; frozen files and
   hashes unchanged (`verify` OK).
3. **Result:** Claude vs Nemotron 0/10 disagreements; Flash-Lite vs Nemotron 0/10; Flash-Lite vs Claude 0/10. Stop rule clear.
   Small sample: the baseline's 30-item overlap plus the PM's blind scores is the real validation.
4. Nemotron kept running for judging.
