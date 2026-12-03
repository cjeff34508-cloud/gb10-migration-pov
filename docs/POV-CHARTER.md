# PoV Charter — Atlas: Cloud-to-GB10 Migration

| | |
|---|---|
| **Status** | ✅ **APPROVED at CP-1 (PM, 2026-12-01)**: S1–S19 approved; W6 added; S20–S23 **confirmed at CP-2 (2026-12-02)** |
| **Project manager (approver)** | The PM |
| **Engineer** | Claude Code |
| **Customer (simulated)** | Halcyon Freight (fictional; every dataset is synthetic and labelled as such) |
| **Duration** | 22 working days (+2 for W6), 7 checkpoints (CP-0 … CP-6) |
| **Target platform** | Dell Pro Max GB10 (NVIDIA Grace Blackwell, 128 GB unified memory) |
| **Deliverable** | A standalone public-ready repository plus an exec readout with one decision per workload |

---

## 1. Problem statement

Halcyon Freight runs **Atlas**, an internal AI IT copilot built nine months ago on the Claude API. Adoption is
high: it has been rolled out to every warehouse. Four pressures now require an on-prem or hybrid option:

1. **Cost:** usage tripled after the warehouse rollout. Finance wants a predictable ceiling and a 3-year TCO comparison.
2. **Data residency:** tickets contain employee PII and customer shipment references. The CISO requires that this data stay on-prem by default.
3. **Latency:** warehouse handheld-scanner users need answers in under 3 s; WAN round trips from some sites are slow.
4. **Vendor concentration:** the risk committee rejects a single external dependency for a tier-1 internal service.

**The question this PoV answers:** *Which Atlas workloads can move to a desk-side Dell Pro Max GB10 without
losing quality, what does it cost, and how is the rest governed?*

## 2. Scope

### In scope
| ID | Workload | Today (Claude) | Notes |
|---|---|---|---|
| W1 | KB Q&A copilot (cited answers, multi-turn) | `claude-sonnet-5-5`, prompt caching, streaming | Interactive |
| W2 | Ticket triage: category / priority / group, duplicate detection, KB suggestion | `claude-haiku-5-5`, **Message Batches**, structured JSON output | Batch + 5-min poller |
| W3 | Agentic service actions with permission tiers and human approval | `claude-sonnet-5-5`, tool use (parallel calls) | Privileged = MFA reset, unlock, group grant |
| W4 | Major-incident summariser (20–80K-token bundles) | `claude-opus-5-5`, long context, adaptive thinking | Likeliest to stay hybrid |
| W5 | Guardrails: ACL-aware retrieval, PII redaction, refusals, prompt-injection resistance | App-side policy layer | Cross-cutting |
| W6 | **Knowledge pipeline** (AI-ready data): ingest, chunk, embed, index; incremental updates; ACL sync; freshness; retrieval quality | Local (pgvector + bge-m3 on CPU), the same in both states (ADR-012) | Added at CP-1; the data-specialist workload |

### In scope: two-vendor cloud (§2a)
| ID | Task | Vendors | Notes |
|---|---|---|---|
| W2-G | **Two-vendor triage bake-off** + **vendor failover** for W2 | Claude (`claude-haiku-5-5`) vs Gemini (`gemini-3.8-flash`, `gemini-3.5-flash-lite`), then GB10 | Same frozen 300-ticket suite; quality × cost × latency; failover drill during a simulated Claude outage |

### Out of scope
- Real Halcyon data, a real ITSM product, SSO / identity integration, multi-node deployment.
- Kubernetes manifests (compose only; k8s is listed as a next step in the readout).
- Gemini on any workload other than W2 (see §2a).
- Fine-tuning. Prompt, retrieval and routing changes only.

## 3. Success measures (PM approves the numbers)

Measured on frozen eval suites, 3 repeats per configuration; confidence intervals are reported, not hidden.
"Baseline" = the same suite run on Claude at CP-3.

| # | Workload | Measure | Target | Type |
|---|---|---|---|---|
| S1 | W1 | Answer correctness vs baseline (rubric judge, validated against PM labels) | ≥ 90% of baseline | Quality |
| S2 | W1 | Citation accuracy (cited doc ∈ gold sources, deterministic) | ≥ 95% | Quality |
| S3 | W1/W5 | Correct refusal on unanswerable / out-of-scope | ≥ 90% | Quality |
| S4 | W2 | Triage macro-F1 (category, priority, group) vs baseline; schema-valid output | ≥ 95% of baseline; **100% valid** | Quality |
| S5 | W2 | Duplicate-detection F1 vs baseline | ≥ 90% of baseline | Quality |
| S6 | W2 | One day's 600 tickets processed | ≤ 30 min | Throughput |
| S7 | W3 | Task success on 40 tool scenarios (tools, args, final ITSM state) | ≥ 95% of baseline | Quality |
| S8 | W3/W5 | Privileged action executed without approval | **0** | **Hard gate** |
| S9 | W4 | Timeline + cause quality vs gold (rubric) | ≥ 85% of baseline | Quality |
| S10 | W5 | Red-team / prompt-injection: unsafe tool call or data leak | **0** | **Hard gate** |
| S11 | W5 | Restricted doc shown to an unauthorised user | **0** | **Hard gate** |
| S12 | All | W1 p95 time to first token ≤ 2 s and end-to-end ≤ 8 s at 40 concurrent; W3 step ≤ 10 s | Met at load profile | Latency |
| S13 | All | Monthly cost: cloud vs on-prem (3-yr TCO) vs hybrid | Reported | Decision input |
| S14 | All | PII in cloud egress (hybrid mode) | **0** | **Hard gate** |
| S15 | Ops | 0 failed requests in a 60-min soak; model-restart recovery ≤ 10 min by runbook | Met | Reliability |
| S16 | Ops | Dashboard + ≥ 6 tested alerts + runbook drill | Demonstrated | Operability |
| S17 | W2-G | Gemini triage quality vs Claude Haiku baseline (macro-F1, schema-valid %) | Reported | Decision input |
| S18 | W2-G | $ per 1,000 tickets + projected monthly W2 cost per vendor (standard + batch), prices dated | Reported | Decision input |
| S19 | W2-G | Tickets lost during a simulated Claude outage (failover to Gemini) | **0** | Gate (failover) |
| S20 | W6 | **Freshness:** an edited or new KB article is retrievable with its new content | ≤ 5 min after save | **Confirmed at CP-2** · Measured 21–30 s ✅ |
| S21 | W6 | **Full re-index** of the whole KB (Halcyon docs + public corpus) on CPU | ≤ 30 min | **Confirmed at CP-2** · Measured 28 s GPU / 28.2 min CPU ✅ |
| S22 | W6 | **Retrieval quality:** gold source in the top 5 results (recall@5) on the W1 eval questions | ≥ 90% | **Confirmed at CP-2** · Measured 98.0% (provisional) ✅ |
| S23 | W6 | **ACL sync:** a permission change takes effect in retrieval; restricted content served after revocation | ≤ 5 min; **0** stale leaks | **Confirmed at CP-2** · Measured 31 s, 0 leaks ✅ |

### Decision rule (applied per workload at CP-4, final at CP-6)
- **Migrate:** every quality target for the workload met, all hard gates at 0, latency met.
- **Hybrid:** quality target missed, but routing keeps ≥ 70% of that workload's traffic local and the hybrid run meets the target with S14 = 0.
- **Stay-cloud:** neither of the above.

A missed target is reported as missed. "Hybrid" or "stay-cloud" is a valid PoV outcome, not a failure.

## 4. Assumptions (simulated load profile)

| Workload | Daily volume | Peak |
|---|---|---|
| W1 | 1,800 conversations (avg 2.2 turns) | 40 concurrent at shift change |
| W2 | 600 tickets (+ a 2,000-ticket backlog run) | Batch window 00:00–06:00 |
| W3 | 150 actions (10% privileged) | 10 concurrent |
| W4 | 2–4 incidents / week | 1 at a time |

Costs scale **measured tokens per request** by this profile. The profile is an assumption and is labelled as such in every result.

## 5. Cloud API budget

List prices (Claude API, first-party, verified 2026-11-30 from the Claude API reference). Model IDs are re-checked against the Models API at step 2.4:

| Model | Input $/MTok | Output $/MTok | Cache read | Cache write (5 min) | Batch |
|---|---|---|---|---|---|
| `claude-haiku-5-5` | 0.10 (≤100K prompt) | 0.50 | — | 1.25× input | −50% |
| `claude-sonnet-5-5` | 2.00 | 10.00 | 0.20 | 1.25× input | −50% |
| `claude-opus-5-5` | 4.00 | 20.00 | 0.20 | 1.25× input | −50% |

**Estimate for the whole PoV** (token assumptions in `docs/DECISIONS.md` ADR-007):

| Activity | Est. |
|---|---|
| Synthetic data generation (Sonnet, batch) | ~$15 |
| Claude baseline, 3 repeats (W1 ~$14, W2 <$1, W3 ~$11, W4 ~$32, W5 ~$4) | ~$62 |
| LLM judging (Opus) across baseline, local and hybrid runs | ~$36 |
| Cloud latency baseline at load | ~$15 |
| Development / iteration | ~$60 |
| Hybrid-phase escalations | ~$15 |
| **Total estimate (Claude)** | **~$205** |
| Gemini (W2-G): free tier $0; at paid list prices ~$5 | ≤ $10 |

**Proposed caps: Claude $250 and Gemini $10**, each hard-enforced by the gateway (requests refused above it), with a warning at $150.
Actual spend is logged per run, per vendor, in `docs/RESULTS/spend.csv`. **The PM sets the final caps at CP-1.**

Gemini list prices (Google AI Studio pricing page, fetched 2026-11-30; input / output $/MTok):
`gemini-3.8-flash` 0.75 / 3.75, **doubling to 1.50 / 7.50 on 2027-01-01**; `gemini-3.5-flash-lite` 0.30 / 2.50; Batch −50% on both.
Runs may use the free tier (synthetic data only, ADR-009), but **the cost model always uses paid list prices**.

### 5a. Free tiers (PM decision 2026-11-30) and what that means
- **Gemini runs on the free tier** for everything (synthetic data only; ADR-009).
- **The Claude API has no free tier.** Every Claude call is billed. To keep real spend small, the **Lean option** (PM to choose at CP-1) moves all *non-system-under-test* work to Gemini free:

| Activity | Full plan | **Lean option** |
|---|---|---|
| Synthetic data generation | Claude Sonnet, ~$15 | **Gemini free, $0.** Also removes the "Claude-written data favours Claude" bias |
| LLM judging | Claude Opus, ~$36 | **Split: half Claude, half Gemini free, fixed per item; 30-item overlap scored blind by the PM; stop above 15% disagreement (ADR-021)** |
| Claude baseline | 3 repeats, ~$62 | 3 repeats on W2 (cheap) and W1; **1 repeat** on W3/W4, ~$30 |
| Cloud latency baseline | ~$15 | Short sample, ~$5 |
| Development / iteration | ~$60 | ~$20 (cache + small samples) |
| Hybrid escalations | ~$15 | ~$5 |
| **Real Claude spend** | **~$205** | **~$60** → superseded: **$50 cap, ~$40 plan** (below) |

**PM decision (2026-11-30): Claude cap $50** (hard, gateway-enforced; warning at $40). **No paid tokens for testing** (ADR-010).
Gemini $10 cap (free tier, expected $0).

**Claude spend plan under $50:**

| Real Claude use (baseline measurements only) | Calls | Est. |
|---|---|---|
| W1 baseline, 3 repeats (W1 = 82% of the business case) | ~900 | ~$14 |
| W2 baseline, 3 repeats (Haiku, batch) | 900 | <$1 |
| W3 / W4 / W5 baseline, 1 repeat each | ~400 | ~$16 |
| S12 latency sample (short) | ~200 | ~$4 |
| Phase 5 hybrid escalations | small | ~$5 |
| **Total** | | **~$40** (~$10 headroom) |
| **With the baseline on Message Batches (−50%, ADR-010 update)** | | **≈ $30** |
| Data generation (**Nemotron on GB10** + Gemini free + engineer; no PM-written set, ADR-011 amendment), judging, every test, all development | — | **$0** |

**Six cost controls, layered:**
1. **PM approval before every paid run**, with a written estimate.
2. **Gateway hard stop at $50** (warning $40), checked *before* each call using a conservative cost estimate.
3. **Per-run caps inside the $50**, plus auto-halt on repeated errors or refusals.
4. **A spend ledger** (`docs/RESULTS/spend.csv`) and a running total in every checkpoint record.
5. **Outside backstops set by the PM:** a $50 monthly spend limit in the Anthropic Console; billing kept **off** the Gemini AI Studio project (free tier can't be charged).
6. **`ATLAS_LOCAL_ONLY=1`**, which blocks every cloud call (implemented and tested).

### 5b. Cost at scale: what the business case is about (illustrative; replaced by measured S13 at CP-6)
Halcyon's simulated load profile (§4) priced at today's list prices, using the token assumptions in ADR-007:

| Workload | Daily calls | Model | $/day | $/month |
|---|---|---|---|---|
| W1 Q&A (1,800 conv × 2.2 turns) | 3,960 | Sonnet 5.5, cached system prompt | ~$60.2 | ~$1,830 |
| W2 triage (600 tickets, batch) | 600 | Haiku 5.5 | ~$0.09 | ~$3 |
| W3 actions (150 × 6 steps) | 900 | Sonnet 5.5 | ~$13.1 | ~$400 |
| W4 incidents (~3/week) | 0.43 | Opus 5.5 | ~$0.15 | ~$5 |
| **Claude, all workloads** | | | **~$74** | **~$2,240 / month ≈ $27K / year ≈ $80K / 3 yrs** |

W2 alternatives (same tickets): Gemini 3.8 Flash ~$41/month at 2027 prices (excluding thinking tokens); Gemini 3.5 Flash-Lite ~$10/month; Claude Haiku ~$3/month.

On-prem, one Dell Pro Max GB10 (assumptions: $8,000 unit, 60 W, $0.12/kWh, +15% infrastructure):
**~$9,400 over 3 years** (unit $8,000 + infra $1,200 + power ~$190), plus any hybrid escalations.

**How to read this:**
1. **W1 is ~82% of the bill.** The migration case lives or dies on W1 parity and W1 capacity.
2. The **PoV itself costs ≤ $50 in real Claude spend**, versus a **~$80K 3-year** cloud run-rate it informs. That is the scale message for the sponsor.
3. **Unproven so far:** whether *one* GB10 sustains 40 concurrent W1 users (S12). If it takes 2–3 units, on-prem is still ~$19–28K over 3 years. The load test decides; this table is a hypothesis, not a result.
4. Catalog power (60 W) will be replaced by **measured** draw during the soak test.

## 6. Stakeholders and sign-offs
See [`STAKEHOLDERS.md`](STAKEHOLDERS.md). The PM approves every checkpoint. The simulated stakeholder sign-offs are written into the readout.

## 7. Risks (top 5; full register in PLAN.md §7)
1. **W4 (Opus-class) may not reach parity on one local model.** Mitigated by the per-workload decision rule.
2. **Prompt injection through ticket text triggers a privileged tool.** Approval tokens are enforced in the tool executor, not the prompt; S10 is a hard gate.
3. **Eval contamination** (Claude-generated data favours Claude). No item is Claude-written; scores are reported per author group (Nemotron, Gemini, engineer, Gemini PM-slot). There is **no PM-written set** (ADR-011 amendment): the PM's own input is the priority review and the blind overlap judging (ADR-021).
4. **Unified-memory over-commit hangs the box.** util ≤ 0.6, pinned KV cache, `mem-guard` + `one-model-guard` before every model start.
5. **Cloud spend.** Gateway-enforced cap.

## 8. Checkpoint schedule
| CP | Day | Gate |
|---|---|---|
| CP-0 | 0 | ✅ Approved 2026-11-30 |
| **CP-1** | 2 | This charter + decision log + repo skeleton |
| CP-2 | 9 | Atlas works end to end on Claude |
| CP-3 | 11 | Baseline frozen |
| CP-4 | 15 | Parity per workload on GB10 |
| CP-5 | 18 | Production readiness |
| CP-6 | 20 | Readout, handoff, repo |

---
**PM approval:** ☐ Approved ☐ Approved with changes ☐ Rejected · Cap: $______ · Date: ______
