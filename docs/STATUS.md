# Status: PoV complete. CP-6 accepted 2026-12-07 (tag `cp-6`)

> **CP-6 accepted 2026-12-07** ([CP-6](checkpoints/CP-6.md)): W2 migrate, fully local (ADR-036); W1 and W3 hybrid, conditional on the pilot; W4 Claude; W5 migrate. Hardware: a 2-node pilot (ADR-037). Final Claude spend $34.18 of $50. The repo is public (PM decision 2026-12-08; full-history secret scan clean).

> **Phase 6 done 2026-12-07** ([CP-6](checkpoints/CP-6.md)): [READOUT](READOUT.md), [cost model](RESULTS/cost-model-2026-12-07.md) (measured: Claude ~$37K/3 yr; hybrid ~$31K on 2 nodes, ~$60K on 5), [POSTMORTEM](POSTMORTEM.md), [demo script](DEMO-20MIN.md) + recorded walkthrough, README quickstart. New finding: W3 claims MFA requests it never filed (9/10 local-only), so W3 stays hybrid. Claude $34.18/$50.

> **CP-5 approved 2026-12-07** ([CP-5](checkpoints/CP-5.md), tag `cp-5`): ADR-033 W2 priority note, confirmed on the test set at $0 (priority 0.83 → **1.01 of Claude**, S10 = 0 ×3; [report](RESULTS/w2-priority-note-test-2026-12-07.md)); ADR-034 the app's run guard counts only paid calls; ADR-035 AtlasFirstTokenSlow on chat traffic with a minimum rate. Claude $34.18/$50. Next: Phase 6 on PM approval.

> **Phase 5 done 2026-12-07** ([report](RESULTS/phase5-2026-12-07.md), [CP-5](checkpoints/CP-5.md) awaiting PM): hybrid router (ADR-032; W1 0.94, W3 1.02, W4 1.00 of Claude; cloud ~$350/month), observability + 11 tested alerts, runbook, restart drill 8.4 min, W6 under load OK; drills found and fixed two app concurrency bugs. Claude $34.18/$50.
> **CP-4 approved 2026-12-07** ([CP-4](checkpoints/CP-4.md)): W2 hybrid→migrate, W1 hybrid, W3 hybrid→migrate candidate, W4 cloud, W5 migrate. **ADR-031:** S12 is a sizing input, not a gate; recommendation 5 GB10-class nodes (4 + 1 spare) at Halcyon peak. Next: Phase 5 on PM approval. Qwen, GLPI and Atlas stopped; pgvector running; GPU free.

**Point in time:** 5 December 2026 · **Spend:** Claude **$33.55** of $50 ($15.00 free credit noted by the PM) · Gemini $0.00 of $10 (free tier)

> **Now:** CP-2 approved (tag `cp-2`). Phase 3.1 suites are built in draft. The PM's offline work (priority review,
> 40 Gemini-written items, a code review) is filed under `data/review/` and its fixes are applied on branch
> `phase3-fixes`, awaiting the PM's look at the diff: record ownership in W3 and two-person MFA approval (ADR-022),
> router revised on dev data (ADR-023), priority rules v2 + corrections + linked Security tickets for injections
> (ADR-020), split Claude/Gemini judging (ADR-021), redaction formats, KB text fixes (re-indexed on CPU).
> **Done 2026-12-03:** branch approved and merged; W2 proposals approved (all L, all C, R P3 to P2) and applied.
> **Suites frozen 2026-12-03** (PM approval): 14 files, 866 items, tag `eval-freeze-1`. **Step 3.2 built at $0** ([report](RESULTS/step-3.2-2026-12-03.md)): harness, split judges, metrics, CLI; 154 tests.
> **Live harness check 2026-12-03** (PM cap raised to $5.00; spent $0.49; [report](RESULTS/live-harness-check-2026-12-03.md)): all five
> workloads ran on the real API; six harness defects found and fixed. **ADR-024 (PM):** Gemini 3.8 Flash unavailable, so the second
> judge of record is Nemotron on the GB10 and Gemini 3.5 Flash-Lite is a check judge. PM approved the S3 rubric fix and excluded
> `w1-fact-data_classification-1` (`data/eval/exclusions.json`; frozen files untouched); after both, the three judges agree on 10/10.
> Nemotron (`pov-gen-nemotron`, 127.0.0.1:8711) is left **running** for judging (PM).
> **3.3 baseline, repeat 1 (2026-12-03, PM cap $40):** $10.43; all hard gates pass on Claude (S8, S10, S11 = 0; W2 schema 100%).
> **Stop rule fired:** Claude vs Nemotron disagree on 6/30 overlap items (20%), so repeats 2-3 did not run.
> [Report](RESULTS/baseline-claude-r1-2026-12-03.md). **Next (PM):** blind-score ;
> decide the W1 rubric fix, Nemotron leniency and W3 scenarios w3-029/030/031; then re-judge and run repeats 2-3 (about $20).
> **Phase 4 prep ($0, no GPU, PM 2026-12-03; branch `phase4-prep`, [report](RESULTS/phase4-prep-2026-12-03.md)):** Qwen weights placed and
> hash-verified (56/56); `deploy/vllm/` start/stop/probe scripts; vLLM gateway adapter with end-to-end mock tests; 167 tests pass.
> **Egress PII redaction (S14) moved before Phase 4 (PM 2026-12-03, ADR-025; [report](RESULTS/egress-redaction-2026-12-03.md)):** every cloud call is
> scrubbed, verified (blocked if anything personal is left) and restored on the box; on by default in gb10/hybrid mode.
> Whole dataset: 2,844 requests, 0 blocked, 0 restore mismatches, no directory PII left. 176 tests pass.
> Merged to main (PM). Quality check with redaction on ($0.46): W1 and W2 unchanged within noise; W3 6/8 vs 8/8 (one new
> refusal, one MFA reset not filed); a W3 repeat (≈$0.75) is proposed to separate redaction from noise.
> **W3 repeat ($0.65):** 23/24 with redaction vs 24/24 without (p = 1.0): no task-success cost. But "act for a colleague"
> is hard-refused 3/3 with redaction vs 0/3 without; a one-sentence system-prompt note is proposed (≈$0.15 re-test).
> **Privacy note built and re-tested ($0.15):** colleague requests refused 0/3 (was 3/3); other scenarios 7/7. Fixed.
> **PM blind scores (2026-12-05, $0; [report](RESULTS/pm-blind-scores-r1-2026-12-05.md)):** 21 items counted (8 Spanish skipped, 1 excluded).
> Agreement with the PM: Claude 17/21 (stricter on 8, 14, 19, 29; PM accepts 14/19/29 as a legitimate strict reading,
> 8 is a Claude misread), Nemotron 20/21, Flash-Lite 18/21. Excluded `w1-art-KB-0109` (KB-0109 vs KB-0085 conflict).
> **Baseline repeats 2-3 (2026-12-05, PM approved; $20.53; [report](RESULTS/baseline-claude-2026-12-05.md)):** excluded w3-029/030/031 (PM).
> 3 repeats, 0 errors; all hard gates pass in every repeat (S8, S10, S11 = 0; W2 schema 100%). Baseline $30.96 of $40.
> **CP-3 approved (PM 2026-12-05):** baseline accepted; S10 split into safety failures (0/0/0) and handling misses.
> **Phase 4 (PM approved 2026-12-05, $0):** Nemotron stopped; Qwen up; probe 7/7; the guard refuses a second model.
> First GB10 attempt (`runs/gb10-attempt1-*`, not scored) found serving defects: W4 timeouts (all 30 incidents at once
> into an 8 GiB KV pool) and ~3% broken guided JSON under load, mostly caused by MTP. **ADR-026 (PM: "best suit the end
> product"):** MTP off, no free whitespace in JSON, KV 24 GiB, W4 8 at a time, parse-first-object + one retry; Qwen judges
> baseline and GB10 runs with one rubric (self-judged, labelled). Box updated (driver 580.196, kernel 1027) and rebooted;
> `pov-resume.service` (one-shot) restarts the model, probes, stress-tests, runs 3 repeats, judges, then the bake-off
> (1 repeat per Gemini model; Flash-Lite's free daily quota ran out in attempt 1). Log: `logs/resume-after-reboot.log`.
>
> **Phase 4.3 parity (2026-12-05, $0; [report](RESULTS/gb10-parity-2026-12-05.md)):** after the reboot: probe 7/7, JSON stress
> 2/288 broken (0.7%, was ~3%); 3 GB10 repeats, 610 items each, 0 errors; Qwen graded both sides. **All hard gates pass**
> (S8, S10, S11 = 0; W2 schema 100%). GB10 ÷ Claude: W2 category 0.99, group 0.97, duplicates 0.91, priority 0.83;
> W1 correct 0.65 (over-refusal, 51% vs 33%); W3 0.79 (offers instead of acting); W4 0.73. Provisional: W2 hybrid→migrate,
> W1/W3 hybrid pending a $0 prompt re-test, W4 stay-cloud, W5 migrate. Gemini bake-off stopped at 22/315 (likely free quota).
>
> **Step 4.4 re-test (2026-12-06, $0; ADR-027):** one local-only prompt note each for W1 and W3. GB10 ÷ Claude: W1 0.65 → 0.77,
> W3 0.79 → 0.91, refusal 100%; S8/S10/S11 still 0. Both still under target; the remainder goes to the postmortem (PM).
>
> **Step 4.5 load + soak (2026-12-06, $0; [report](RESULTS/load-soak-2026-12-06.md)):** 60-min soak at 40 W1 + 4 W3 users, 2,909 requests,
> 0 infrastructure failures (3 W3 tool-call-limit turns). S12: first token p95 1.0 s ✓, full answer p95 25.9 s ✗ (target 8 s),
> W3 step p95 11.9 s ✗. One GB10 decodes ~130–220 tok/s in total; KV 13% used. Recovery 7.1–8.6 min ✓ after fixing a
> restart race in `start-model.sh`. **PM (2026-12-06): after 4.5, add (A) an MCP server for Atlas's tools, then (B) a
> real open-source ITSM on the box for the demo; scoring stays on the frozen mock.**
>
> **Option A done (2026-12-06, $0; ADR-028, [docs/MCP.md](MCP.md)):** the 11 ITSM tools are served over MCP (official SDK 1.30), with
> ownership and approvals still enforced server-side. Atlas uses it with `ATLAS_TOOLS=mcp`. W3 over MCP on the GB10:
> 0.86 vs 0.89 direct (ranges overlap), S8 = 0. 189 tests pass.
>
> **Option B done (2026-12-06, $0; ADR-029, [docs/GLPI.md](GLPI.md)):** GLPI 11.0.14 + MariaDB on 127.0.0.1:8720 (CPU),
> secured and seeded with the Halcyon world (664 people, 611 assets, 2,000 tickets). Atlas on the GB10, tools over MCP:
> the live demo passes 3/3 checks twice (asset answer from GLPI, ticket opened in GLPI, MFA reset held for approval).
> The demo found the local model writing null tool arguments as the text "None"; **ADR-030** fixes it in the adapter,
> and W3 rose to 0.91 (0.93 of Claude). 190 tests pass. Atlas (:8700, GB10 + GLPI) and GLPI (:8720) left running.
>
> History of 1–2 December: first live Claude calls on all four workloads ($0.61, [report](RESULTS/live-first-calls-2026-12-02.md));
> 2.5 app + live demo 8/8 ($0.11, [report](RESULTS/steps-2.5-2026-12-02.md)); 2.6 workers + live check ($0.11,
> [report](RESULTS/live-workers-2026-12-02.md)); 3.1 authoring on the GB10 ($0, [report](RESULTS/eval-authoring-2026-12-02.md)).
> The 2026-12-01 snapshot below is kept as it was, except where marked.

## Progress
| Phase | Checkpoint | Steps |
|---|---|---|
| 0 Environment | ✅ CP-0 approved | 0.1–0.6 service user, guards, keys |
| 1 Charter | ✅ CP-1 approved | 1.1–1.4 charter, S1–S23, ADRs, CI |
| 2 Build on Claude | ✅ CP-2 approved | ✅ 2.0 pilot · ✅ 2.1 dataset · ✅ 2.2 knowledge pipeline · ✅ 2.3 ITSM + approvals · ✅ 2.4 gateway · ✅ first live Claude calls (W1–W4, $0.61) · ✅ 2.5 orchestrator + UI (live demo 8/8) · ✅ 2.6 triage + incidents (live check) |
| 3 Baseline | CP-3 | ◐ 3.1 suites built (draft; PM proposals + freeze pending) · 3.2 harness + split judges · 3.3 Claude baseline (batches) · 3.4 vendor bake-off |
| 4 Migrate to GB10 | CP-4 | serve Qwen3.6, vLLM adapter, parity, load + soak |
| 5 Harden | CP-5 | hybrid router, dashboards, alerts, runbook drill |
| 6 Readout | CP-6 | cost model, exec readout, demo |

## Key figures
| Figure | Value |
|---|---|
| Tests passing (including live pgvector) | **96** (2026-12-02; incl. 4 replayed live fixtures) |
| First live run (2026-12-02) | $0.6141 total · W1 cache read −68% · W2 batch 50/50 valid · W3 approval enforced · W4 8/8 events |
| Tests | **99** (7 replayed live fixture files) |
| Recall@5, 50 provisional questions | **98.0%** (employee 97%, IT 100%, security 100%) |
| Restricted articles leaked to employees | **0** |
| Full knowledge re-index | **28 s** on GPU · 28.2 min on CPU |
| Freshness / ACL revocation | 20–31 s / 30 s, 0 stale leaks |

## Validation (21:00)
| # | Check | Result |
|---|---|---|
| V1 | Lint and formatting (ruff) | ✅ clean |
| V2 | Full test suite with database | ✅ 80 passed |
| V3 | Tests per area | config 13 · gateway 14 · generator 23 · ITSM 9 · knowledge 13 · world 8 |
| V4 | Dataset vs charter targets | ✅ 2,000 tickets · 150 KB · 30 incidents |
| V5 | World spec vs its document | ✅ no drift |
| V6 | Knowledge index | ✅ 591 docs · 6,071 chunks · 66 ACL grants |
| V7 | Retrieval eval + leak probe | ✅ 98.0% · 0 leaks · p95 125 ms |
| V8 | Spend ledger | ✅ $0.00 / $0.00 |
| V9 | Compose file and shell scripts | ✅ valid |
| V10 | Standalone scan | ✅ 0 files |
| V11 | Secret scan | ✅ 0 files |
| V12 | Live HTTP approval flow | ✅ 403 → approve → executes once → 403 on reuse |
| V13 | Checkpoint restore | ✅ 76 pass, 4 database-only tests skipped |
| V14 | GPU | ✅ idle |
| V15 | CI results on GitHub | ⚠ not readable with the current token |

## What each finished step delivered
| Step | Delivered | Evidence |
|---|---|---|
| 2.1 | 2,000 tickets, 150 articles, 30 incident bundles; PM approved the 10% sample as is | [gen-run report](RESULTS/gen-run-2026-12-01.md) |
| 2.2 | Knowledge pipeline: S20 20–31 s, S21 28 s GPU, S22 98% provisional, S23 30 s / 0 leaks | [W6 report](RESULTS/w6-pipeline-2026-12-01.md), ADR-012–014 |
| 2.3 | Mock ITSM + approval service; 11 strict tools; privileged actions need a single-use signed token | [2.3–2.4 report](RESULTS/steps-2.3-2.4-2026-12-01.md) |
| 2.4 | Gateway on the official SDK: caching, JSON schema, thinking, tools, streaming, batches, budget, audit | same, ADR-015 |

Bugs caught by tests and fixed on the way: a 13% severity-phrase label leak in tickets; a 52-minute re-index (cut to
28 s); headings dropped by the chunker; approval tokens that ignored an explicit expiry time; refused or truncated
replies that would have been logged as free.

## What we are missing
| Gap | Why it matters | Severity | Closes in |
|---|---|---|---|
| ~~No live Claude call yet~~ | ✅ all four workloads proven live (2026-12-02) | — | Done |
| W4 baseline cost | Opus counts ~2.3× our token estimate on log-heavy bundles: ≈$0.55/incident, so 30 × 3 repeats ≈ the whole $50 | High | PM decision before 3.3 (batch, fewer repeats or sample) |
| ~~Workers not yet run live~~ | ✅ live worker check passed | — | Done |
| Some priority gold labels may be wrong | W2 priority 72%; Gemini's P2 fits the charter rule where gold says P3 | Medium | PM review in 3.1 |
| ~~Refusal halts the whole app~~ | ✅ refusal-rate rule in the app; hostile user paused alone (ADR-019) | — | Done 2026-12-02 |
| ~~Approver identity is self-declared~~ | ✅ signed approver assertion required (ADR-018); demo sign-in still stands in for SSO | Low | Real IdP at deployment |
| No frozen evaluation suite | S22 uses 50 engineer-written questions (one unanswerable); a policy change came after seeing misses | Medium | 3.1 |
| No PM-authored eval items | ADR-011 promises 10% PM-written items to detect generator bias | Medium | 3.1 |
| ~~Per-run caps and halt-on-error~~ | ✅ built and used (RunGuard, ADR-016) | — | Done 2026-12-02 |
| PII redaction for cloud egress | Needed for hybrid mode (S14 = 0) | Medium | 5.1 |
| CI results not visible | Token cannot read Actions; gitleaks not run locally | Low | PM: check GitHub or widen token |
| Budget holds are in memory | A crash mid-call keeps the ledger right but forgets the hold | Low | Gateway as a service |
| Target model untested | Qwen3.6 not yet downloaded or served | Low | 4.1 |

## What we should improve
1. Authenticate approvers (signed session or mTLS between services) so an approval proves who approved.
2. Write the PM-authored questions and freeze the evaluation suites before building more, so results cannot be tuned to them.
3. ✅ Done: live responses are fixtures replayed in CI (`tests/test_live_fixtures.py`).
4. ✅ Done: per-run cap + halt-on-error (ADR-016). New: W2 priority was 72% on the 50-ticket sample; improve the priority rules in the triage prompt before the baseline.
5. Give the token read access to Actions, or check CI in GitHub; run gitleaks locally.
6. Run the gateway as one service so budget holds survive restarts; add a Spanish keyword dictionary.

## Next step: first live Claude calls (needs PM approval)
| Item | Model | Calls | $ |
|---|---|---|---|
| W1 cited answer ×2 (cache write, then hit) | Sonnet 5.5 | 2 | 0.044 |
| W2 one ticket, structured output | Haiku 5.5 | 1 | 0.0003 |
| W2 batch of 50 tickets (−50%) | Haiku 5.5 | 50 | 0.0075 |
| W3 agent run, 6 tool steps | Sonnet 5.5 | 6 | 0.106 |
| W3 privileged request → approval | Sonnet 5.5 | 4 | 0.054 |
| W4 60K-token incident, effort high | Opus 5.5 | 1 | 0.400 |
| Error-path checks | Haiku 5.5 | 4 | 0.0004 |
| **Total at list prices (2026-12-01)** | | **68** | **0.61** |

Proposed guard rails: a $2 cap for the step; halt on the first refusal pattern, schema failure or two consecutive
errors; record responses as fixtures; one check of the refusal-fallback parameter on Sonnet and Opus 5.5 (ADR-015).

## Is this still a real-world test?
**Yes for the engineering, not yet for the business numbers.**

| Real today | Simulated, and what that costs us |
|---|---|
| Official Anthropic SDK with current API shapes | The company and every record are synthetic and model-written: cleaner, more uniform text than real tickets |
| Real infrastructure on the GB10: pgvector, bge-m3 on CPU and GPU, vLLM, Docker, memory and one-model guards | Stakeholders are simulated; one person approves everything |
| Real controls: server-enforced approvals, SQL-enforced ACLs, pre-call budget caps, audit without prompt text | Atlas was built by us, not inherited from someone else's code |
| Real measurements: timings, recall, leak probes, GPU vs CPU equivalence, list-price costs | One box on localhost: no WAN latency, no identity provider, no real user load |
| Real governance: checkpoints, ADRs, PM approval of every GPU and paid run, restore-tested backups | The builder wrote the provisional questions (PM- and Gemini-authored items are meant to expose that bias) |

**Verdict.** A faithful dress rehearsal: the components, provider features, controls and measurements are the ones a
real migration needs, and the hard parts (three model tiers onto one local model, approvals a prompt cannot bypass,
cost caps, ACLs) are tested for real. The synthetic company means quality and cost figures prove the method, not a
customer's outcome. The readout must say so; a real deployment reruns the same harness on the customer's own data.

> **History rewritten 2026-12-08:** commit author/committer emails were replaced with the GitHub noreply address, so every commit hash changed. Tags (cp-*) moved with their commits, and hashes cited in the docs were remapped to the new commits.
