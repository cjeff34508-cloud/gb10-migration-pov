# Status: CP-2 approved; Phase 3.1 suites built (draft); paused for PM items and review

**Point in time:** 2 December 2026 · **Spend:** Claude **$0.8331** of $50 ($15.00 free credit noted by the PM) · Gemini $0.00 of $10

> **2026-12-02 update.** The PM approved the first live run with a **$1.50 cap** and a halt-on-error rule (built first,
> ADR-016). W2 (single + 50-ticket batch), W1 (cached, cited) and four error-path checks passed for **$0.037**. The run
> **halted at W3** on an HTTP 400: one tool schema used a form the strict validator rejects. Fixed, regression-tested
> and verified free with the token-counting endpoint. W3 and W4 have not run. **Next: PM approves resuming them
> (estimate $0.56).** → **Resumed on PM approval: W3 tools, W3 approval flow and the W4 Opus incident (8/8 gold events) all pass, $0.5768.** Report: [`RESULTS/live-first-calls-2026-12-02.md`](RESULTS/live-first-calls-2026-12-02.md).
> **Later on 2026-12-02:** PM chose Message Batches for the W4 baseline (ADR-017, ≈$25). **Step 2.5 built at $0**:
> orchestrator, W5 policy layer, chat UI with a "served by" badge, approver screen, and proven approver identity
> (ADR-018; [report](RESULTS/steps-2.5-2026-12-02.md)). 112 tests pass. **Next: PM approves the live demo (≈$0.08,
> cap $0.25)**, then 2.6 and CP-2. → **Demo run (PM cap $2.50): 8/8 pass for $0.1068**, incl. an injection attempt
> that was refused and granted nothing. Two small bugs fixed; one rule question for the PM (refusal-halt in the app).
> **Step 2.6 built at $0** (refusal-rate rule ADR-019 first): triage poller + batch backlog writing to the ITSM, and the
> incident summariser in interactive and batch form ([report](RESULTS/steps-2.6-2026-12-02.md)). 126 tests pass.
> **Live worker check passed ($0.112):** poller 3/3, batch 20/20, Opus batch 6/7 events, Gemini adapter live.
> **CP-2 approved as is (tag `cp-2`).** S20–S23 confirmed; ADR-013/015/018 accepted. **Phase 3 started:** W2 and W4
> suites built (draft), priority review sheet for the PM; W1 (158), W3 (36), W5 (36) then authored on the GB10 + Gemini free tier, $0
> ([report](RESULTS/eval-authoring-2026-12-02.md)). **Paused:** waiting for the 40 PM items and the priority review, then freeze.
> Point-in-time report: https://claude.ai/artifact/VkxxWRVveJKrygigYK2vMN · local checkpoint `pov-p3-1-pause-20261202-1006`.
> The 2026-12-01 snapshot below is kept as it was, except where marked.

## Progress
| Phase | Checkpoint | Steps |
|---|---|---|
| 0 Environment | ✅ CP-0 approved | 0.1–0.6 service user, guards, keys |
| 1 Charter | ✅ CP-1 approved | 1.1–1.4 charter, S1–S23, ADRs, CI |
| 2 Build on Claude | ✅ CP-2 approved | ✅ 2.0 pilot · ✅ 2.1 dataset · ✅ 2.2 knowledge pipeline · ✅ 2.3 ITSM + approvals · ✅ 2.4 gateway · ✅ first live Claude calls (W1–W4, $0.61) · ✅ 2.5 orchestrator + UI (live demo 8/8) · ✅ 2.6 triage + incidents (live check) |
| 3 Baseline | CP-3 | frozen eval suites, judges, Claude baseline, vendor bake-off |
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
