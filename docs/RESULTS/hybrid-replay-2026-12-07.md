# Step 5.1: hybrid routing, offline replay (2026-12-07)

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
