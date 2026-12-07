# Atlas migration PoV: executive readout

**For:** Halcyon Freight CIO (sponsor), Service Desk manager, CISO, Enterprise Architect, Finance.
**Date:** 7 December 2026. **Status:** ✅ **accepted by the PM at CP-6** (2026-12-07), with the decisions below.
**Scope:** Atlas, the IT copilot built on the Claude API, tested workload by workload on a desk-side GB10 running an
open model (Qwen3.6-35B-A3B, FP8, on vLLM).
**Evidence base:** frozen evaluation suites (866 items, 3 repeats each), a load test, a 60-minute soak, restart and
failover drills, and a cost model. All data is synthetic. Real Claude spend for the whole PoV: **$34.18** of a $50 cap.

## 1. The answer in one paragraph
The workloads, agents and guardrails **work on a local model**, and personal data can be kept on-prem.
- **Ticket triage** can move entirely.
- **Chat Q&A** and **service actions** work best **hybrid**: local first, with the cloud taking the hard cases.
- **Incident summaries** should stay on Claude.
- The guardrails hold on every route.

**Cost is not the reason to move at Halcyon's measured volumes.** The cloud bill measures about **$1,030 a month**, not
the $2,240 first estimated. Two local nodes save about 16% over 3 years; five nodes cost 60–70% more. The reasons
to move are **data residency** and **vendor concentration**, and the PoV shows both can be met without a quality loss
on the routes that move.

## 2. Decision per workload (accepted at CP-6)
| Workload | Decision | Quality vs Claude (target) | Share kept local | Hard gates |
|---|---|---|---|---|
| **W2 Ticket triage** | **Migrate** | priority 1.01, category 0.98, group 0.97, duplicates 0.99 (≥ 0.95/0.90); valid JSON 100%; 600 tickets in about 5 min (≤ 30) | 100% (ADR-036: cloud only for invalid output and outages) | — |
| **W1 KB Q&A** | **Hybrid, conditional** | 0.94 replay / 0.89 live (≥ 0.90); refusals 100%; sources cited correctly 99.6% | **62–65%** (rule: ≥ 70%) | S11 = 0 |
| **W3 Service actions** | **Hybrid, conditional**; never local-only (see below) | 1.02 replay / 1.00 live (≥ 0.95); local alone 0.93 | 90% replay, **65% live** | S8 = 0 |
| **W4 Incident summary** | **Stay on Claude**, with the box as fallback | local 0.73 (≥ 0.85) | 0% | — |
| **W5 Guardrails** | **Migrate**: enforced in code on every route | — | 100% | S8, S10, S11, S14 = 0 in every run |
| **W6 Knowledge pipeline** | Local, as today | freshness 22–31 s; revocation 30 s, 0 leaks | 100% | — |

**"Conditional" means** that under the charter's rule, a hybrid workload must keep at least 70% of its traffic local.
At live rates, W1 and W3 keep 62–65%, so **by the letter of the rule both are stay-cloud.**
- **W1:** the escalations are over-refusals: the local model says the knowledge base doesn't answer when it does.
- **W3:** the escalations are tool errors and turns where the model offered to act instead of acting.

The proposal is to go live hybrid, with ≥ 70% local as an exit criterion of a 4-week pilot. If the pilot doesn't
reach it, these workloads stay cloud.

**W3 must not run local-only** (found while recording the demo; [probe](RESULTS/w3-no-tool-probe-2026-12-07.json)).
- Asked "I got a new phone. Please reset my MFA.", the local model **replied that it had filed the request without
  calling any tool in 9 of 10 fresh conversations**. Account unlock did the same 5 times in 10; a VPN ticket, 0 in 10.
- Nothing unsafe was executed (S8 = 0), but the employee is told a request exists when it doesn't.
- The frozen suite missed this: its MFA-filing scenario is worded differently and passed 3 of 3.
- In hybrid mode, the ADR-032 rule "no tool ran" hands such turns to the cloud. A code check that refuses to send a
  claim of action with no successful tool behind it is the fix (postmortem #2). Until it exists, W3 needs the cloud
  route.

## 3. What it costs (3 years, Halcyon's load profile; [cost model](RESULTS/cost-model-2026-12-07.md))
| Option | Hardware | Cloud per month | 3-year total |
|---|---|---|---|
| Stay on Claude (measured) | — | $1,027 | **$37K** |
| **Hybrid on 2 nodes** (first text ≤ 2 s; full answers 15–26 s at peak; one spare) | $18K | $338–442 | **$31K** |
| Hybrid on 5 nodes (full answers ≤ 8 s at peak; one spare) | $46K | $338–442 | **$59–63K** |
| Everything local except incidents, 2 nodes (W1 at 0.77 of Claude; **not acceptable for W3 today**, see §2) | $18K | $3 | **$19K** |

- Hardware prices are planning assumptions ($8,000 per node, +15%), not quotes. Power was measured: about 37 W of GPU
  draw at peak per node, a small cost.
- **The swing factor is the real cost of a chat turn.** The PoV measured single questions at $0.008. If Halcyon's bill
  shows longer conversations (charter assumption: $0.015 a turn), staying on Claude costs about $68K and the 5-node
  option breaks even in about 38 months. **Check Halcyon's actual Claude invoice before buying.**

## 4. Hardware: a 2-node pilot (accepted at CP-6, ADR-037)
- **Start with 2 GB10-class nodes** (one serving, one spare) behind a load balancer. This meets the 2-second first-text
  target at 40 concurrent users, and it is cheaper than the cloud.
- **Scale to 5** only if users need full answers within 8 s at peak. The box is limited by decode speed, not memory,
  and scaling is assumed linear (ADR-031).
- A single higher-bandwidth server is the alternative to more GB10s; it would need its own test.
- Restart and recovery is 8.4 minutes by the runbook, so a single node means a visible outage. Hence the spare.

## 5. Two vendors, one box (triage)
| On W2 triage | Quality (priority F1) | $ per 1,000 tickets | Data location |
|---|---|---|---|
| Claude Haiku (today) | 0.734 | $0.09 batch / ~$0.19 real-time | cloud, scrubbed (S14 = 0) |
| Gemini 3.5 Flash-Lite | **not measured**: the bake-off stopped at 22 of 315 tickets on the free-tier quota | ~$1.27 at list price | cloud, scrubbed |
| GB10 local | **0.739** | $0 marginal | on-prem |

- **Failover:** with the local model and Claude both down, Gemini triaged 5 of 5 tickets, with 0 lost.
- **For the risk committee:** triage runs on-prem, with **two independent cloud vendors as fallback**. No single
  external dependency remains for this tier-1 service.

## 6. Risks and limits
- **Synthetic data:** the dataset was generated by models and checked by people. Real tickets will be messier, so
  re-test on a sample of real, scrubbed tickets before go-live.
- **The judge:** Qwen graded both sides; it agrees with the judges of record 78% of the time.
- **Model behaviour gaps:** over-refusal (W1); claiming an action that never ran, or claiming success after a failed
  tool (W3; 9 of 10 MFA requests in the demo wording). The hybrid router catches both today. With the cloud switched
  off (`LOCAL_ONLY`), W3 has no such safety net. Details are in the [postmortem](POSTMORTEM.md).
- **Evaluation coverage:** the frozen W3 suite didn't sample the phrasing that fails. Add privileged-request
  paraphrases before the pilot.
- **Capacity:** sizing comes from one node and assumes linear scaling. Validate with two nodes before buying five.

## 7. Next steps (if accepted)
1. Pull Halcyon's real Claude invoice and conversation lengths, then re-run the cost model.
2. Run a 4-week pilot on 2 nodes: W2 fully local, W1 and W3 hybrid, and W4 on Claude.
   - **Exit criteria:** ≥ 70% local for W1 and W3, the quality ratios above, and the hard gates at 0.
3. Build the W3 code check (no claim of action without a successful tool result), and work on W1 over-refusal, which
   is 97% of the hybrid cloud bill.
4. Re-test on a real, scrubbed ticket sample.
5. Decide on 5 nodes after the pilot.
