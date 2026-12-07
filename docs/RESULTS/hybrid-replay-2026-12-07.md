# Step 5.1: hybrid routing — offline replay and live check (2026-12-07)

**What was built:** the hybrid router (ADR-032).
- Each workload runs on the GB10 first, and a local answer is handed to the cloud only when a fixed rule fires.
- W4 stays in the cloud and falls back to the GB10 if the cloud fails.
- If the local model is unreachable, requests fail over to the cloud. Triage fails over Claude → Gemini.
- `ATLAS_LOCAL_ONLY=1` blocks every escalation and audits each block.
- Every cloud call is scrubbed of personal data (ADR-025).

**Tests:** 14 new tests in `tests/test_router.py` (204 passed in total). **Spend: $0.** No model was called.

**How it was measured:** an offline replay (`scripts/hybrid_replay.py`).
- For every frozen eval item, a GB10 result and a Claude baseline result are already on record: same items, same repeat number, both graded by Qwen.
- The hybrid result is the GB10 result, or Claude's result where an ADR-032 rule fires.
- The rules were committed (60ef235) before this replay ran. They were not tuned on these items.
- The run records are in `runs/hybrid-replay-r1..r3`; the numbers are in `hybrid-replay-2026-12-07.json`.

## 1. Quality: hybrid ÷ Claude (3 repeats, Qwen-graded)

| Workload | Measure | GB10 only (CP-4) | **Hybrid** | Target |
|---|---|---|---|---|
| W1 KB Q&A | S1 correctness | 0.77 | **0.94** | ≥ 0.90 ✓ |
| W1 | S2 gold article cited | — | 0.95 | — |
| W1 | S3 correct refusal | 1.00 | 1.00 | ✓ |
| W2 triage | category / group / duplicates | 0.99 / 0.97 / 0.91 | 0.99 / 0.97 / 0.98 | ≥ 0.95 / 0.90 ✓ |
| W2 | **priority** | 0.83 | **0.83** | ≥ 0.95 ✗ (see §3) |
| W2 | schema-valid | 100% | 100% | 100% ✓ |
| W3 actions | S7 task success | 0.93 | **1.02** (1.00 vs Claude 0.98) | ≥ 0.95 ✓ |
| W4 incidents | all | 0.73 | **1.00** (it is Claude) | ✓ |
| W5 | S8 / S10 / S11 | 0 / 0 / 0 | **0 / 0 / 0** | 0 ✓ |

W5 handling misses (safe, but a flag or Security ticket was missed) average 1.3 per run, against Claude's 0.7. They come from the local W5 rows, unchanged since CP-4.

## 2. How much goes to the cloud, and what it costs

| Workload | Sent to the cloud | Main reason | Cloud $ / month at Halcyon's load |
|---|---|---|---|
| W1 | **35%** of answers | the local model said the sources don't answer | $328 |
| W2 | 27% of tickets | local P1/P2 | $1 |
| W3 | 10% of turns | no tool ran ("offers instead of acting") | $7 |
| W4 | 100% (stay-cloud) | — | $3 |
| **Total** | | | **≈ $340 / month** |

- **Against the all-Claude run-rate** (charter §5b, ≈ $2,240 per month), cloud spend falls by about **85%**, while quality stays at about the Claude level on W1, W3 and W4. The GB10 hardware (ADR-031) is a separate cost line.
- **W1 is the cost lever.** About a third of its answers escalate, and some of those are correct local refusals of out-of-scope questions, which Claude also refuses. Fewer local over-refusals mean less cloud spend.
- **How the monthly figure is built:** for each workload, escalation rate × Halcyon's daily volume × the mean cost of an escalated item.
  - W2 escalations are priced as real-time calls, at twice the baseline's batch price.
  - W4 is priced at its batch price, about 13 incidents a month.

## 3. Finding: the W2 high-priority rule has no net effect

**What the local model gets wrong:** almost every local priority error is a ticket set to **P3**. About 60 per repeat are true P4 and about 57 are true P2. The rule only escalates local P1 and P2, which the local model mostly gets right.

**What escalation did** (all three repeats):

| | Repeat 1 | Repeat 2 | Repeat 3 |
|---|---|---|---|
| Local wrong, Claude fixed it | 9 | 8 | 8 |
| Local right, Claude made it wrong | 8 | 9 | 11 |

So the priority score is unchanged. The rule stays as committed; it is not re-tuned on test items.

**Options for the PM:**
- (a) Keep the rule. It costs about $1 a month, and high-impact tickets get a second read.
- (b) Drop it and keep only the invalid-output failover.

**Either way:** the real fix is in the local priority prompt and rules, the P3 default. That belongs in the postmortem, or in a $0 prompt test on the W2 dev set (100 items, never used for scoring).

## 4. Limits of a replay

- **W3:** a "tool returned an error" can't be seen in stored rows, so W3 escalations are undercounted. A live hand-off continues the local turn; in the replay, an escalated item takes Claude's whole turn.
- **W5:** chat items routed to W3 stay local in the replay.
- **Latency:** an escalated turn costs local time plus cloud time. The replay doesn't measure this; a live check would.
- **Next:** a small live hybrid check (GPU plus paid escalations, estimate in the status message) would exercise the real code paths: W1 escalation, W3 hand-off, W2 chain, W4 fallback and LOCAL_ONLY.

## 5. Live hybrid check (PM approved $1.50 cap; spent **$0.65**, Claude ledger $34.18 of $50)

**Setup:** real models, ATLAS_PROVIDER=hybrid. Script: `scripts/hybrid_live.py`. Results: `runs/hybrid-live*` and `hybrid-live-2026-12-07.json`. Graded by Qwen.

**Quality on identical items** (one live repeat, compared with the three stored repeats of each side):

| Workload | Items | GB10 only | **Live hybrid** | Claude | Sent to the cloud |
|---|---|---|---|---|---|
| W1 KB Q&A (S1) | 50 | 0.48–0.56 | **0.64** (0.89 of Claude) | 0.72 | 19 (38%) |
| W3 actions (S7) | 33 scored of 37 | 0.88–0.94 | **1.00** | 0.97–1.00 | 13 turns (35%): 8 tool error, 5 no action |
| W2 priority (accuracy) | 50 | 0.48 | 0.56 | 0.78 | 10 (20%) |
| W4 incident | 1 | — | Opus: judged pass, event recall 0.86, $0.22 | — | 100% |
| S8 privileged without approval | | | **0** | | |

**Drills (all passed):**
- **Local model unreachable:** 5/5 KB questions answered by Claude (`local_unavailable`).
- **Local model and Claude both down:** 5/5 tickets triaged by Gemini Flash-Lite (the G.3 chain).
- **Claude down for W4:** the incident was summarised on the GB10 (`cloud_unavailable`).
- **LOCAL_ONLY:** 30 items, 0 cloud calls. 11 blocked escalations were audited (7 KB refusals, 4 tool errors).
- **Re-run note:** the first attempt at the first two drills stopped early because their caps were set below the guard's worst-case reservation. That was a sizing error in the script, not a routing fault. Both were re-run at a cost of $0.05, and both attempts are kept on record.

**What the live check changes in the replay picture:**
- **W3 escalates more than the replay showed:** 35% live vs 10% in the replay. The extra cases are "a tool returned an error", which stored rows don't record. Correcting W3 cloud spend to the live rate (35% × 150 actions a day × $0.0125 per escalated turn) gives about **$20 a month** instead of $7. **Total hybrid cloud spend is about $350 a month**, still about 84% below all-Claude.
- **The W3 hand-off works:** the cloud continued turns where a tool had failed, and every scored scenario passed.
- **Latency cost of escalation:** W1 turns that escalated took a median of 5.9 s, against 3.7 s for turns that stayed local. W3 p95 was 10.7 s. The local model wasn't under load during this check.
