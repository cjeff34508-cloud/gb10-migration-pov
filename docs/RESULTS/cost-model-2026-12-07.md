# S13 cost model: cloud vs on-prem vs hybrid (step 6.1, 2026-12-07)

> **Updated at CP-6 for ADR-036:** W2 no longer escalates P1/P2, so hybrid cloud spend is $338–442 a month (was $339–443). The 3-year totals in $K are unchanged. The PM chose the 2-node pilot (ADR-037).

**Cost:** $0, no model was called. **Script:** `scripts/cost_model.py`.
**Output:** [cost-model-2026-12-07.json](cost-model-2026-12-07.json) and
[power-2026-12-07.json](power-2026-12-07.json). Every figure traces to a result file named below.

## Headline
- **At Halcyon's measured volumes, the cloud bill is about $1,030 a month, not the charter's illustrative $2,240.**
  The charter (§5b) assumed $0.015 per chat turn. The Claude baseline measured $0.008 per question.
- **The recommended 5-node hybrid costs more over 3 years than staying on Claude:** about $59–63K against about $37K.
  It breaks even in 70–83 months. Five nodes buy latency (8-second full answers) and a spare; they do not pay for themselves.
- **A 2-node hybrid is cheaper than Claude:** $31K over 3 years, breaking even in month 27. It meets the first-token
  target with a spare, but full answers take about 15–26 s at peak instead of 8.
- **The case for moving is residency and vendor concentration, not cost.** Cost is neutral to favourable at 1–2 nodes,
  and unfavourable at 5 unless real chat turns cost more than measured.
- **My Phase 5 summary said hybrid was "about 84% below all-Claude". That was wrong.** It compared measured hybrid spend
  with the illustrative $2,240. Measured against measured, hybrid cloud spend is **57–67% below** all-Claude
  ($338–442 against $1,027), before hardware.

## Inputs (all measured unless marked)
| Input | Value | Source |
|---|---|---|
| Claude $ per item: W1 question / W2 ticket (batch) / W3 action / W4 incident | $0.0081 / $0.00009 / $0.0145 / $0.229 | baseline-r1..3, 3 repeats |
| Load profile (assumption, charter §4) | W1 3,960 turns/day; W2 600 tickets/day; W3 150 actions/day; W4 13/month | charter |
| Hybrid cloud $/month: replay (ADR-032 + ADR-033 + ADR-036) | $338 | hybrid-replay-adr036 |
| Hybrid cloud $/month: live escalation rates (W1 38%, W3 35%; W2 $0 under ADR-036) | $442 | hybrid-live-2026-12-07 |
| GPU power, idle / charter peak / maximum load | 11 / 37 / 41 W (p95 at peak: 51 W) | power-2026-12-07 (nvidia-smi) |
| Whole-box power used | 77 W (GPU 37 W + 40 W **allowance** for CPU, memory, storage, fans) | assumption: no whole-box sensor |
| Power, worst case | 240 W (power-supply rating) | assumption |
| Node price / infrastructure / electricity | $8,000 / +15% / $0.12 per kWh | **assumptions**, charter §5b; not quotes |

## Three years, Halcyon's load profile
| Scenario | Nodes | Cloud $/month | Hardware | Power 3y (worst) | **Total 3y** | Break-even vs Claude |
|---|---|---|---|---|---|---|
| All-Claude today (measured) | 0 | 1,027 | — | — | **$37.0K** | — |
| Hybrid, 5 nodes (ADR-031: 8 s full answers, N+1) | 5 | 338 | $46.0K | $1.2K ($3.8K) | **$59.4K** | 70 months |
| Hybrid, 5 nodes, live escalation rates | 5 | 442 | $46.0K | $1.2K | **$63.1K** | 83 months |
| Hybrid, 2 nodes (first token ≤ 2 s, N+1) | 2 | 338 | $18.4K | $0.5K ($1.5K) | **$31.0K** | 27 months |
| Hybrid, 1 node (the PoV box; no spare) | 1 | 338 | $9.2K | $0.2K | **$21.6K** | 14 months |
| Local except W4, 5 nodes (`LOCAL_ONLY` for W1–W3) | 5 | 3 | $46.0K | $1.2K | **$47.3K** | 47 months |
| Local except W4, 2 nodes | 2 | 3 | $18.4K | $0.5K | **$19.0K** | 18 months |
| *Sensitivity: charter W1 turn cost, all-Claude* | 0 | 1,876 | — | — | *$67.5K* | — |
| *Sensitivity: charter W1 turn cost, hybrid 5 nodes* | 5 | 629 | $46.0K | $1.2K | *$69.8K* | *38 months* |

"Local except W4" keeps every W1–W3 request on the box. Its W1 quality is 0.77 of Claude (ADR-027), against 0.89–0.94
for hybrid: it is a price point, not a recommendation.

## What moves the answer
1. **Real chat cost per turn.** The baseline measured single questions. Real conversations average 2.2 turns, and later
   turns carry the history. If a turn costs what the charter assumed ($0.015), all-Claude is about $67.5K over 3 years,
   and the 5-node hybrid comes close to break-even within 3 years (38 months). **Measure this from Halcyon's own Claude
   bill before buying hardware.**
2. **Node count.** Hardware is 59–97% of the on-prem total. The number of nodes follows from the latency target
   (ADR-031), so the business has to choose between 8-second full answers on 5 nodes and first text in 2 s on 2 nodes.
3. **W1 escalations.** W1 is 97% of hybrid cloud spend ($328 of $338). Its escalations are over-refusals: the local
   model says the sources do not answer. Halving them saves about $165 a month.
4. **Growth.** Usage tripled last year. Cloud cost grows in step with it, but so does the node count, because the box
   is decode-bound and scaling is assumed linear (ADR-031). Growth alone does not change the ratio.
5. **Power is small.** Even at the 240 W worst case, 5 nodes cost $3.8K over 3 years, against $46K of hardware.

## Excluded from both sides (stated, not estimated)
- Staff time to run the nodes, or to manage the vendor relationship.
- Hardware support contracts.
- Rack, network and load balancer.
- Software subscriptions.
- Price changes: Claude and Gemini prices are as checked on 2026-11-30, and Gemini 3.8 Flash doubles on 2027-01-01.

These favour the cloud side; a real business case would add them from Halcyon's own rates.
