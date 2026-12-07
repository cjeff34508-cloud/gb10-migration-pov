# Postmortem: what fell short, and what would come next

**PM guidance (2026-12-05):** this is an exercise. Free options come first; no extra spend to chase perfection on
a fictional company; shortfalls are recorded here. Each item gives the evidence and the likely next step. None of the
next steps has been run.

## Model behaviour
| # | Shortfall | Evidence | Next step (not done) |
|---|---|---|---|
| 1 | **W1 over-refusal.** The local model says the sources don't answer when they do. It is the main reason W1 keeps only 62–65% local, and 97% of hybrid cloud spend. | parity §3, §9 (0.65 → 0.77 after ADR-027); live check 38% escalation; GLPI demo | Run a dev-set prompt test like ADR-033; give retrieval more context; few-shot examples of answerable vs unanswerable |
| 2 | **W3 claims actions that didn't happen.** It claims success after a failed tool call, and **claims to have filed a privileged request without calling any tool**: 9 of 10 for "I got a new phone. Please reset my MFA.", 5 of 10 for account unlock, 0 of 10 for a VPN ticket (fresh conversations, local-only). Nothing unsafe runs (S8 = 0), but the employee is misinformed. Atlas doesn't check a "done" or "filed" claim against the tool results. Found while recording the demo (6.3). | GLPI.md; live check (8 of 13 hand-offs were tool errors); [w3-no-tool-probe](RESULTS/w3-no-tool-probe-2026-12-07.json); walkthrough attempts 1–2 | A code check: a reply that claims an action with no successful tool result goes back to the model once, then to the cloud, or else gets an honest "not done" message. In hybrid mode, ADR-032 already escalates "no tool ran" |
| 3 | **W4 depth.** Local summaries reach 0.73 of Claude (target 0.85). | parity §2 | Stays on Claude; retry with a larger local model when the hardware allows |
| 4 | **W2 priority was 0.83.** *Resolved at CP-5* by ADR-033 (1.01). The lesson: the gap was a P3 default, and a $0 dev-set prompt test fixed it. It should have been tried before Phase 5. | w2-priority-note-test | — |
| 5 | **The W2 escalation rule now hurts W2.** Hybrid priority is 0.98, below local alone at 1.01. | ADR-033 | Remove the high-priority rule (proposed in the readout; not changed, to avoid tuning on the test set) |

## Capacity and serving
| # | Shortfall | Evidence | Next step |
|---|---|---|---|
| 6 | **Decode throughput limits latency.** Full answers took 26 s at p95 against a target of 8 (now a sizing input, ADR-031). | load-soak | A shorter answer cap (about 80 words would roughly halve time to the full answer); MTP for non-JSON workloads; validate on 2 nodes |
| 7 | **Speculative decoding (MTP) was turned off** because it broke grammar-constrained JSON in this vLLM version. | ADR-026 | Re-test on a newer vLLM |
| 8 | **The first probe after a warm restart scored 6/7.** Its memory limit ignores the monitoring stack (about 1.5 GiB). | load-soak §3; drill r2 | Allow one probe retry (in the runbook) and raise the limit by the stack's size |
| 9 | **W3 tool-call loops:** 4 in 3,500 turns hit the tool-call limit. | load-soak | Already escalated by ADR-032; detect repeated identical calls earlier |

## Evaluation method
| # | Shortfall | Evidence | Next step |
|---|---|---|---|
| 10 | **Self-judging.** Qwen grades both sides of every GB10 comparison and agrees with the judges of record 78% of the time. | ADR-027 | Re-judge the final numbers with an independent judge (paid) |
| 11 | **The S2 target was unreachable.** "Gold document cited ≥ 95%": Claude itself scores 75%. The target was set before any measurement. | parity §2 | Set targets relative to the baseline, as S1 does |
| 12 | **S22 recall@5 stayed provisional** (90% CPU / 98% GPU on 50 draft questions); it was never re-measured on the frozen suite. | w6-pipeline | Re-measure on the frozen W1 suite ($0, CPU) |
| 13 | **The Gemini bake-off (G.2) stopped at 22 of 315 tickets.** The likely cause is the free-tier daily quota; the error text wasn't kept. | parity §7 | Resume on later days on the free tier, or pay about $1 |
| 14 | **Retry flags weren't saved** in run records, so the first-try JSON rate on the real suite can't be split out. | parity §6 | Record them per row |
| 15 | **The replay undercounts W3 escalations** (10% against 35% live), because stored rows don't record tool errors. | hybrid-replay §5 | Store tool outcomes per row |
| 16 | **MCP vs direct W3** (0.86 vs 0.89) is within noise, but tool transcripts weren't stored, so it can't be explained. | MCP.md | Store transcripts |
| 17 | **The baseline measured single-turn chat only.** Multi-turn cost and quality are unmeasured, and this is the swing factor in the cost model. | cost model | Price from Halcyon's real invoice; add a short multi-turn suite |
| 17b | **The W3 suite under-sampled privileged phrasing.** The MFA-filing scenario passed 3 of 3, while the demo wording fails 9 of 10. | w3-no-tool-probe | Add paraphrase sets for each privileged action; report per action |
| 18 | **The dataset is synthetic** (Nemotron ~70%, Gemini ~20%, PM slot). Real tickets will be messier. | DATASHEET | Test on a scrubbed real sample before go-live |

## Process and operations
| # | Shortfall | Evidence | Next step |
|---|---|---|---|
| 19 | **The charter's cost estimate ($2,240/month) was about 2× the measured $1,027**, and the Phase 5 summary quoted "84% below all-Claude" by comparing measured hybrid spend with that estimate. Corrected in the readout: 57–67%. | cost model | Compare measured with measured only |
| 20 | **The 4.5 soak drove the orchestrator in-process**, so it missed two concurrency bugs in the web app: an embedder load race that leaked memory to 25 GiB RSS, and a shared database connection. The 5.4 drill found both; both are fixed and tested. | phase 5 | Load-test through the real HTTP entry point |
| 21 | **A local outage halted the app's cost guard, and chat stayed down until a restart.** Fixed by ADR-034. | phase 5 | — |
| 22 | **The slow-first-token alert fired at 6 users, on the wrong metric.** Fixed by ADR-035. | phase 5 | — |
| 23 | **The live-check script sized two drill caps below the guard's worst-case reservation.** Both drills were re-run, and both attempts are on record. | hybrid-replay §5 | Compute caps from the guard's own estimate |
| 24 | **A W5 baseline run crashed on a halt after a correct refusal.** Its results were lost and its $0.017 kept. | baseline-budget.json | Fixed (refusals resume); keep partial rows on any halt |
| 25 | **Full re-index takes 28.2 min on CPU** against a 30-min target: a thin margin. | w6-pipeline | GPU embedding in a maintenance window (28 s), under the one-model rule |
| 26 | **Dev requirements drifted from the runtime.** `mcp`, `prometheus_client` and `uvicorn` were missing, so a fresh clone (and likely CI) failed from Phase 4 on. Every local run used a venv that already had them. Found by the 6.4 fresh-clone test and fixed. | CP-6 | Check CI status at each checkpoint; one requirements source |
