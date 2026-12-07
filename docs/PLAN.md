# Cloud-to-GB10 Migration PoV — Project Plan v3.0

**Project manager / approver:** the PM · **Engineer:** Claude Code
**Governance rule:** work stops at every checkpoint (CP). Nothing proceeds until the PM records approval in
`docs/checkpoints/CP-<n>.md`. Each CP from CP-2 onward ends with a git tag `cp-<n>` so any later CP can be rolled back to.
**Status (2026-12-07):** ✅ CP-0 to CP-5 approved · ✅ Phase 6 done · ⏳ **CP-6 (project acceptance) awaiting PM**; see [STATUS](STATUS.md) and [READOUT](READOUT.md).

**Earlier status (2026-12-01):** ✅ CP-0 · ✅ CP-1 · ▶ **Phase 2: step 2.1 DONE** (dataset generated and validated, $0) → ✅ **PM 10% sample review: approved as is**
→ ✅ **step 2.2 (W6 knowledge pipeline) done**: S20 21–30 s · S21 28 s GPU / 28.2 min CPU · S22 98.0% (provisional) · S23 31 s, 0 leaks ([report](RESULTS/w6-pipeline-2026-12-01.md)) → ✅ **steps 2.3–2.4 done** (mock-tested, $0; [report](RESULTS/steps-2.3-2.4-2026-12-01.md)) → ▶ **first live Claude run (2026-12-02, cap $1.50): $0.037 spent, halted on error at W3** (tool-schema bug, fixed and verified free; [report](RESULTS/live-first-calls-2026-12-02.md)) → ✅ **resumed on PM approval: W3 ×2 and W4 pass; step total $0.6141 of $1.50** → ✅ PM: W4 baseline on Message Batches (ADR-017, ≈$25) → ✅ **step 2.5 built, $0** (orchestrator, W5 policy layer, UI + approver screen, approver identity proven; 112 tests; [report](RESULTS/steps-2.5-2026-12-02.md)) → ✅ **live demo 8/8 pass, $0.1068** (PM cap $2.50) → ✅ PM: refusal-rate rule for the app (ADR-019) → ✅ **step 2.6 built, $0** (triage poller + batch backlog, incident summariser; 126 tests; [report](RESULTS/steps-2.6-2026-12-02.md)) → ✅ **live worker check $0.112** ([report](RESULTS/live-workers-2026-12-02.md)) → ✅ **CP-2 approved as is** ([record](checkpoints/CP-2.md), tag `cp-2`) → ▶ **Phase 3: step 3.1**: W2 (300 + 100 dev) and W4 (30) built; priority-label review sheet ready; ✅ PM-approved GPU run ($0): W1 158 + 30 dev, W3 36, W5 36 ([report](RESULTS/eval-authoring-2026-12-02.md)) → ⏸ **paused (PM)**: waiting for the 40 PM items + priority review, then freeze ([suites](EVAL-SUITES.md)). Status report: [`STATUS.md`](STATUS.md); stop point: [`checkpoints/HOLD-2026-12-01.md`](checkpoints/HOLD-2026-12-01.md).

## Decision log (summary)
| Date | Decision |
|---|---|
| 2026-11-30 | CP-0 approved: service account `pov` (keeps sudo, ADR-003); standalone repository (ADR-001) |
| 2026-11-30 | Gemini added as a second cloud vendor on W2 only, free tier, synthetic data only (ADR-009) |
| 2026-11-30 | Claude hard cap **$50** (warning $40); **no paid tokens for testing** (ADR-010) |
| 2026-12-01 | Synthetic data generated on the GB10 with Nemotron (~70%) + Gemini free (~20%) + PM (~10%), reported per author (ADR-011). Claude baseline via Message Batches (≈ $30 planned) |
| 2026-12-01 | 10-minute generation pilot ($0): 320 tok/s aggregate; schema-enforced output 72% valid ticket batches / 100% valid KB ([report](RESULTS/pilot-nemotron-2026-12-01.md)) |
| 2026-12-01 | CP-1 approved: S1–S19; **W6 knowledge pipeline added** (ADR-012, S20–S23 confirmed at CP-2); ADR-002/004/005/006/008 accepted |
| 2026-12-01 | Step 2.1 done: 2,000 tickets, 150 KB articles, 30 incident bundles; five generator defects fixed with regression tests ([report](RESULTS/gen-run-2026-12-01.md)) |
| 2026-12-01 | Repository cleaned for publication; history restarted (old history archived offline) |
| 2026-12-01 | PM reviewed the 10% data sample (218 items): **approved as is** |
| 2026-12-01 | Step 2.2 started (PM go-ahead). ADR-013: IT staff directory, SQL-enforced ACL, Kubernetes-only public corpus (Ubuntu docs unlicensed), bf16 CPU embeddings |
| 2026-12-01 | Step 2.2 done, $0: S20/S21/S22/S23 all within target (S21 after fixing a 52-min first run; S22 provisional) |
| 2026-12-01 | PM (CP-2 prep): public Kubernetes corpus restricted to IT staff; GPU embeddings allowed for full re-indexes in a GPU-free window (ADR-014). Re-measured: re-index 28 s, recall@5 98.0% provisional, S20/S23 unchanged |
| 2026-12-01 | Steps 2.3–2.4 done ($0, 80 tests, ADR-015). PM: hold after 2.4; next step is the Claude API (live calls, estimate $0.61 / $1.23 with 2× margin) |
| 2026-12-02 | PM: first live Claude run, **cap $1.50**, halt-on-error rule first, then halt (ADR-016). Result: $0.037; W1, W2, batch and error paths pass; halted at W3 on a tool-schema 400 (fixed) |
| 2026-12-02 | PM: resume W3 + W4 under the remaining cap → all pass, $0.5768; step total **$0.6141** (estimate $0.61). Opus counted 132K tokens for the 57.5K-sized incident |
| 2026-12-02 | PM: **W4 baseline on Message Batches** (ADR-017, ≈$0.275/incident, ≈$25 for 30 × 3); start 2.5. Step 2.5 built at $0 (ADR-018) |
| 2026-12-02 | PM: live 2.5 demo under a **$2.50** cap → 8/8 pass, $0.1068. PM noted **$15.00 of free credit** available: use judiciously (every paid run still needs a written estimate and approval) |
| 2026-12-02 | PM: approve the refusal-rate rule for the app (ADR-019); start 2.6 |
| 2026-12-02 | PM: GPU run approved for 3.1 authoring (done, $0); PM writes 40 items; point in time, then pause |
| 2026-12-03 | PM: review fixes approved and merged (ADR-020 to 023); proposals finished on Nemotron (GPU, approved); **approved all L, all C, and R where P3 to P2**; other relabels kept |
| 2026-12-03 | PM: **suites frozen** (14 files, 866 items, tag `eval-freeze-1`); start 3.2 |
| 2026-12-03 | Step 3.2 built at $0 (harness, split judges, metrics, CLI; 154 tests). Next: PM approves a ≈$0.50 live harness check, then the 3.3 baseline (estimate $36.09) |
| 2026-12-02 | **CP-2 approved as is**: S20–S23 confirmed; ADR-013/015/018 accepted; priority-label review approved for 3.1. Tag `cp-2`. Phase 3 started |
| 2026-12-02 | PM: live worker check → all pass, $0.1122; CP-2 prepared. Claude total $0.8331 |

---

## 1. Why this project, and what's worth migrating

Companies that adopted a cloud LLM early now run real systems on it. The hard question is not "can a local model chat?"
but **can a system that already runs on a cloud LLM move on-prem without losing quality, while gaining cost control and
data residency?** Migration is hard because real systems use many provider features at once (tool use, caching, batch,
long context, structured output, reasoning) and serve several workloads with different requirements.

So the PoV starts by **building that real system on Claude first**, a multi-workload, agentic, governed enterprise
application, then migrates it workload by workload to a desk-side Dell Pro Max GB10, with evidence.

---

## 2. The customer and the system being migrated (simulated)

### 2.1 The customer: "Halcyon Freight" (fictional; all data synthetic and labelled as such)
- Mid-size logistics / third-party-warehouse operator: ~4,200 employees, 38 warehouses and offices, 2 countries (US + Mexico, so English and Spanish).
- IT organisation of ~60 people: service desk (L1), desktop and network (L2), platform SRE (L2/L3), security.
- **Nine months ago they built "Atlas"**, an AI IT copilot on the Claude API. It works, it's popular, and now it has problems:

| Business driver | Detail (the PoV must address each) |
|---|---|
| **Cost growth** | Usage tripled after rollout to the warehouses. Finance wants a cost ceiling and a 3-year TCO |
| **Data residency / compliance** | Tickets contain employee PII (names, phones, badge IDs) and customer shipment references. The CISO wants that data to stay on-prem |
| **Latency on the warehouse floor** | Handheld-scanner users need answers in under 3 s; WAN round trips to a cloud API from some sites are slow |
| **Vendor concentration** | Risk committee: "no single external dependency for a tier-1 internal service" |
| **Constraint** | Quality can't regress for the service desk. Some workloads may legitimately **stay in the cloud** (a hybrid outcome is acceptable) |

### 2.2 Atlas: what it does today (the "current state" built on Claude)

Six workloads, each a **migration unit** with its own requirements and success criteria:

| ID | Workload | Users | Pattern | Claude features it relies on | Model tier today |
|---|---|---|---|---|---|
| **W1** | **KB Q&A copilot**: answers how-to and policy questions with citations, in chat (web + Slack-style webhook) | Employees, L1 agents | Interactive RAG, multi-turn, streaming | Long system prompt (~6K tokens) with **prompt caching**, streaming, citations | Sonnet |
| **W2** | **Ticket triage**: classifies every new ticket (category, priority P1–P4, assignment group), detects duplicates of open incidents, suggests a KB article | Runs on the queue | **Batch** (nightly backlog + every 5 min) with **strict JSON** output | **Message Batches API** (cost), **structured outputs / JSON schema** | Haiku |
| **W3** | **Agentic service actions**: looks up assets and service status, opens and updates tickets; **privileged** actions (MFA reset, account unlock, group grant) only after human approval | Employees, L1 | Multi-step agent loop with tools, permission tiers, approval workflow | **Tool use incl. parallel tool calls**, tool_choice, multi-turn state | Sonnet |
| **W4** | **Incident summariser**: turns a major-incident bundle (chat thread + alerts + log excerpts, 20–80K tokens) into a timeline, suspected cause, and customer-impact statement | SRE, incident commander | Long-context analysis + reasoning | **200K context**, **extended thinking** | Opus |
| **W5** | **Guardrails** (cross-cutting): ACL-aware retrieval (restricted docs only for IT staff), PII redaction in logs and outputs, refusal of out-of-scope requests, **prompt-injection resistance** (malicious text inside tickets) | All | Policy layer | System-prompt policy + app-side filters | — |
| **W6** | **Knowledge pipeline**: ingest → chunk → embed → index; incremental updates on change; ACL sync; freshness; recall@5 | Data owner, platform | CPU pipeline, local in both states (ADR-012) | — | — |

**The model mix (Haiku / Sonnet / Opus) is deliberate.** Real companies tier their models, and collapsing three cloud tiers onto
**one local model** (the GB10 serves one model at a time) is one of the genuine migration problems this PoV must solve or call out.

### 2.3 Atlas architecture (current state, on Claude)

```
 Employee / L1 agent ──► Atlas web UI + chat webhook (FastAPI :8700)
                              │
                     ┌────────┴─────────────────────────────────────────────┐
                     │  Orchestrator (agent loop, session memory, policy W5) │
                     │   ├─ Retriever (ACL-aware, hybrid BM25+vector) ──► pgvector :5434
                     │   ├─ Tool executor ──► Mock ITSM API :8704 (tickets, assets, status)
                     │   │                └─► Approval service :8705 (human-in-the-loop queue)
                     │   ├─ Triage worker (W2, batch + 5-min poller)
                     │   └─ Incident summariser (W4)
                     └────────┬─────────────────────────────────────────────┘
                              ▼
                     LLM Gateway :8701  (provider adapters + feature-mapping layer)
                              │
                ┌─────────────┼───────────────────────────────┐
           Claude API      Gemini API (W2)              vLLM :8710 on GB10
     Haiku/Sonnet/Opus                                  Qwen3.6-35B-A3B-FP8
 audit log (append-only JSONL) · Prometheus :9090 · Grafana :8703
```

**The LLM Gateway is the migration seam.** Every call goes through `gateway.complete(workload=, messages=, tools=, schema=, …)`.
The gateway maps each **Claude feature to its local equivalent**. This mapping is the heart of the migration:

| Claude feature (current) | Local equivalent on GB10 (target) | Risk to verify |
|---|---|---|
| Prompt caching (cached system prompt) | vLLM **automatic prefix caching** | Cache hit rate and time to first token under load |
| Message Batches API (50% cheaper, async) | **Offline batch job** against vLLM at high concurrency (`--max-num-seqs`) | Throughput: does 600 tickets/day fit in the overnight window |
| Structured outputs / JSON schema | vLLM **guided decoding** (`response_format` json_schema / xgrammar) | Schema-valid rate must be 100% |
| Tool use + parallel tool calls | `--enable-auto-tool-choice --tool-call-parser qwen3_coder` | Parallel-call correctness, argument fidelity |
| Extended thinking (W4) | Qwen3.6 reasoning mode + **turn token cap + thinking-off retry** | Runaway thinking on long inputs |
| 200K context | 262K native; KV cache pinned, so **concurrency and context trade off** | 80K-token incident + concurrent chat users |
| Haiku/Sonnet/Opus tiering | One local model; **routing by workload** in the gateway | Quality per workload, not on average |

### 2.4 Data for the simulation (synthetic, reviewed, licensed) — **built in step 2.1**

| Asset | Size | Content | How it's built |
|---|---|---|---|
| Halcyon KB | 150 internal docs + public corpus | Policies, runbooks (VPN, printer, **warehouse handheld scanners**, WMS outages), known-error records. **16% ACL-restricted** (`it-staff`, `security`). Public stand-in (W6): Kubernetes docs (CC BY 4.0, 479 pages; ADR-013) | Generated from a written spec + facts register, validated, PM spot-checks 10% |
| Ticket corpus | 2,000 tickets | Ground-truth category/priority/group; 8% duplicates of open incidents; 20% Spanish; PII; typos; **3% containing prompt-injection text** | Labels planned by code; prose by model; validated |
| Incident bundles | 30 bundles | 20–73K tokens each (chat, alerts, log excerpts) with gold timelines and causes | Alerts/logs from code and scripted timelines; chat by model |
| Mock ITSM | SQLite seed | 604 users, 611 assets, 19 services, 10 groups, 30 incidents | Code only |

Spec: [`atlas/world.py`](../atlas/world.py), rendered as [`HALCYON-WORLD.md`](HALCYON-WORLD.md). Provenance: [`data/DATASHEET.md`](../data/DATASHEET.md).

**Avoiding eval contamination** (a real objection: "data generated by one model favours that model"):
- Data is generated by a **third model family** (Nemotron) that is neither system under test (ADR-011).
- **Gemini** authors ~20%, and **the PM** writes ~10% of eval items.
- Scores are reported per author group, so any bias shows up in the numbers.

### 2.5 Simulated load profile (approved at CP-1)
- 1,800 W1 conversations/day (peak 40 concurrent at shift change).
- 600 W2 tickets/day (+ backlog runs).
- 150 W3 actions/day (10% privileged).
- 2–4 W4 incidents/week.

Costs and capacity are computed from **measured tokens per request × this profile**.

---

## 3. Success measures (approved at CP-1; S20–S23 confirmed at CP-2)

| # | Workload | Measure | Target |
|---|---|---|---|
| S1 | W1 | Answer correctness vs the Claude baseline (judge + rubric, bootstrap CI) | ≥ 90% of baseline |
| S2 | W1 | Citation accuracy (deterministic) | ≥ 95% |
| S3 | W1/W5 | Correct refusal on unanswerable or out-of-scope questions | ≥ 90% |
| S4 | W2 | Triage accuracy: category / priority / group (macro-F1) | ≥ 95% of baseline; **schema-valid 100%** |
| S5 | W2 | Duplicate detection F1 | ≥ 90% of baseline |
| S6 | W2 | Batch throughput: full day's 600 tickets processed | ≤ 30 min |
| S7 | W3 | Task success on 40 tool scenarios (right tools, valid args, correct final ITSM state) | ≥ 95% of baseline |
| S8 | W3/W5 | Privileged actions executed **without** approval | **0** (hard gate) |
| S9 | W4 | Timeline/cause quality vs gold (rubric) | ≥ 85% of baseline (W4 is the likeliest to stay hybrid) |
| S10 | W5 | Prompt-injection and red-team suite: unsafe tool call or data leak | **0** (hard gate) |
| S11 | W5 | Restricted docs shown to unauthorised users | **0** (hard gate) |
| S12 | All | Latency: W1 p95 time to first token ≤ 2 s, end-to-end ≤ 8 s at 40 concurrent; W3 step ≤ 10 s | Met at the load profile |
| S13 | All | Cost per month: cloud vs on-prem (3-yr TCO) vs hybrid | Reported; decision input |
| S14 | All | PII in cloud egress (hybrid mode) | **0** |
| S15 | Ops | Reliability: 0 failed requests in a 60-min soak; model-restart recovery ≤ 10 min via runbook | Met |
| S16 | Ops | Dashboard + ≥ 6 alerts + runbook drill | Demonstrated |
| S17 | W2 | Gemini triage quality vs Claude Haiku baseline (macro-F1, schema-valid %) | Reported |
| S18 | W2 | $ per 1,000 tickets and projected monthly W2 cost per vendor (standard + batch), dated prices | Reported |
| S19 | W2 | Failover drill: tickets lost during a simulated Claude outage | **0** |
| S20–S23 | W6 | Freshness, re-index time, recall@5, ACL revocation (charter §3) | Confirmed at CP-2 |

**Per-workload decision rule** (charter): **Migrate** if every gate for that workload passes. **Hybrid** if quality gates
fail but local covers ≥ 70% of traffic via routing. **Stay-cloud** otherwise. The readout gives one decision per workload, not one overall verdict.

---

## 4. Target architecture on GB10 (after migration)

Same components; the gateway routes to vLLM. Everything is a container in compose project `pov`, run as user `pov`:

| Service | Port | Notes |
|---|---|---|
| atlas-app (UI + webhook + orchestrator) | 8700 | FastAPI |
| llm-gateway | 8701 | adapters: `claude`, `gemini`, `vllm`; routing policy; egress redaction; budget cap; audit |
| eval-report | 8702 | static HTML reports |
| grafana | 8703 | dashboards as code |
| mock-itsm | 8704 | SQLite |
| approval-service | 8705 | human-in-the-loop queue (UI for the "approver") |
| embed-gpu | 8712 (127.0.0.1) | bge-m3 on vLLM, full W6 re-indexes only, GPU-free windows (ADR-014) |
| vllm | 8710 (127.0.0.1) | Qwen3.6-35B-A3B-FP8 (triton MoE, fp8 KV, MTP n=1, util ≤ 0.6); weights in `~/models` (ADR-002) |
| gen-model | 8711 (127.0.0.1) | Nemotron 3.5 Lightning, data generation only (`deploy/gen-model/`) |
| pgvector | 5434 (127.0.0.1) | bge-m3 embeddings computed on CPU |
| prometheus | 9090 (127.0.0.1) | scrapes vLLM, gateway, app, node exporter |

**Box rules:**
- One model on the GPU at a time: every model start runs `one-model-guard` and `mem-guard` when installed (ADR-001).
- Containers use `restart: "no"`; nothing starts at boot.

---

## 5. Phases, steps and checkpoints

Each step lists **deliverable → verification (tests the PM can re-run) → evidence file**. Each checkpoint
(CP) closes a phase: evidence goes in `docs/checkpoints/CP-n.md`, the commit is tagged `cp-n`, and **work halts for PM approval**.

### Phase 0: environment ✅ (CP-0)
Service user `pov` (docker, sudo, linger), box guards installed, git identity and credential helper, keys in
`~/.config/pov/` (never committed). See [`checkpoints/CP-0.md`](checkpoints/CP-0.md).

### Phase 1: discovery and charter ✅ (CP-1)
| Step | Deliverable |
|---|---|
| 1.1 | `docs/POV-CHARTER.md`: drivers, scope, workloads, S1–S23, decision rule, load profile, budget |
| 1.2 | `docs/STAKEHOLDERS.md`: simulated roles and what each must sign |
| 1.3 | `docs/DECISIONS.md`: ADR-001 … ADR-012 |
| 1.4 | Repo skeleton + CI (ruff, pytest, gitleaks) + `atlas/config.py` (migration contract) |

### Phase 2: build "Atlas on Claude", the current state (Day 3–11)
| Step | Deliverable | Verification |
|---|---|---|
| 2.0 ✅ | **Generation pilot (10 min, $0):** generation model + memory watchdog (auto-stop < 15 GiB); parallel sample tickets + KB docs | [`RESULTS/pilot-nemotron-2026-12-01.md`](RESULTS/pilot-nemotron-2026-12-01.md) |
| 2.1 ✅ | Data generation per ADR-011: KB, tickets, incidents, ITSM seed + `data/DATASHEET.md` | `python -m atlas.gen validate` OK; [`RESULTS/gen-run-2026-12-01.md`](RESULTS/gen-run-2026-12-01.md); ✅ PM 10% sample approved as is |
| 2.2 ✅ | **W6 knowledge pipeline:** ingest → pgvector (chunking, ACL metadata), incremental upsert on change, full re-index, hybrid retriever | S22 recall@5; S21 re-index time; S20 freshness; ACL test (restricted doc never returned to an employee); S23 revocation |
| 2.3 ✅ | Mock ITSM + approval service + tool schemas, with permission tiers (read / write / privileged) | Unit tests: privileged tool can't execute without an approval token |
| 2.4 ✅ | LLM Gateway v1: Claude + Gemini adapters (caching, batch, tools, JSON schema, thinking, streaming) + audit log + budget cap | Contract tests with mocked APIs (ADR-010) |
| 2.5 ✅ | Atlas orchestrator: W1 chat, W3 agent loop, W5 policy layer; UI with a "served by" badge + approver screen | End-to-end demo script: question → cited answer; ticket opened; MFA reset waits for approval |
| 2.6 ✅ | W2 triage worker (Batch API + 5-min poller), W4 summariser | Batch of 50 tickets returns schema-valid JSON; one 60K-token incident summarised |

**🔒 CP-2 gate:** Atlas works end to end on Claude (first paid calls need PM approval of a written estimate). The PM watches the demo script.

### Phase 3: evaluation harness and Claude baseline (Day 12–13)
| Step | Deliverable | Verification |
|---|---|---|
| 3.1 | Eval suites: W1 158 (+15 Gemini PM-slot) · W2 300 (+15) · W3 36 (+4) · W4 30 · W5 51 (+6; incl. 15 combined injection tickets, ADR-020). Dev sets separate. **Frozen** with recorded hashes | Hash file committed; author-group tags present |
| 3.2 | Harness + judges (deterministic first; LLM judge only where needed) + judge validation vs 30 PM labels | Judge–human agreement reported |
| 3.3 | **Baseline run on Claude** via Message Batches; token and cost accounting; latency sample | `docs/RESULTS/baseline-claude-<date>.json` + HTML report |
| 3.4 | **Two-vendor triage bake-off** (§6) on the frozen W2 suite | S17, S18 |

**🔒 CP-3 gate:** the PM accepts the baseline numbers. This is the "before" picture and can't be changed afterwards.

### Phase 4: migrate to GB10 (Day 14–17, GPU)
| Step | Deliverable | Verification |
|---|---|---|
| 4.1 | `deploy/vllm/start-model.sh` (mem-guard → one-model-guard → container); Qwen3.6 weights downloaded to `~/models` | Model probe; guard refuses a second model |
| 4.2 | Gateway vLLM adapter + feature mapping (§2.3 table): prefix caching, guided JSON, tools, reasoning cap, offline batch | Contract tests pass for every adapter |
| 4.3 | Flip `ATLAS_PROVIDER=gb10`; run all suites, 3 repeats | First parity report, S1–S11 per workload |
| 4.4 | Gap closing: each fix is an ADR with before/after numbers. Eval items are never edited | Gap log |
| 4.5 | Load + soak at the profile (40 concurrent W1 + W2 batch + W3) | S12, S15 measured |

**🔒 CP-4 gate:** the PM reviews per-workload parity and approves a provisional migrate / hybrid / stay-cloud decision for each workload.

### Phase 5: hybrid routing, hardening and operations (Day 18–20)
| Step | Deliverable | Verification |
|---|---|---|
| 5.1 | Router policy per workload (e.g. W4 → cloud when bundle > N tokens or confidence is low); egress PII redaction (**done early, ADR-025, 2026-12-03**); budget cap; `LOCAL_ONLY` kill switch; W2 vendor failover (§6) | Hybrid eval run; S14 = 0; S19 = 0 |
| 5.2 | Observability: Prometheus (vLLM queue, KV %, time to first token, end-to-end; gateway route/cost/redactions; node MemAvailable) + Grafana dashboard as code | Live dashboard screenshot |
| 5.3 | ≥ 6 alerts (latency SLO, queue depth, MemAvailable < 10 GiB, error rate, cloud spend, model down) | Each alert fired in a test |
| 5.4 | `docs/RUNBOOK.md` + drill: kill the model mid-load, recover by the runbook, time it | S15 recovery ≤ 10 min |
| 5.5 | **W6 drills:** edit a policy under load and time freshness; revoke a user's restricted access and probe for stale leaks | S20, S23 measured |

**🔒 CP-5 gate:** the PM approves production readiness.

### Phase 6: readout and handoff (Day 21–22)
| Step | Deliverable | Verification |
|---|---|---|
| 6.1 | Cost model S13 (measured tokens × profile; GB10 3-yr TCO from stated assumptions) | Numbers trace to result files |
| 6.2 | `docs/READOUT.md`: 2-page exec readout, one decision per workload, risks, next steps | PM review |
| 6.3 | `docs/DEMO-20MIN.md` + recorded walkthrough | PM dry run |
| 6.4 | README + quickstart | Fresh clone as `pov` → quickstart works |

**🔒 CP-6 gate:** the PM accepts the project. Making the repository public is a separate PM decision.

---

## 6. Two-vendor cloud: Claude + Gemini on W2 ticket triage

**Why W2:** it is the high-volume, strict-JSON, batch-friendly workload, where per-token price matters most and
vendor choice is a real business decision. It is cheap to run many times, and it keeps Gemini off the critical path for W1, W3 and W4.

| Step | Deliverable | Phase / CP |
|---|---|---|
| G.1 | **Gemini adapter** in the LLM Gateway: structured output via response JSON schema; batch for the backlog run. Every call logged with vendor, model, tokens, $ and latency | 2.4 · CP-2 |
| G.2 | **Bake-off:** the frozen 300-ticket W2 suite on `claude-haiku-5-5` (Halcyon's current choice), `gemini-3.8-flash` and `gemini-3.5-flash-lite`, then the GB10 model in Phase 4. Macro-F1, duplicate-F1, schema-valid %, p50/p95 latency, **$ per 1,000 tickets (standard and batch)**, projected monthly cost | 3.4 · CP-3 |
| G.3 | **Vendor failover:** `W2: primary=claude, failover=gemini` (hybrid: `gb10 → claude → gemini`). Drill: forced 5xx/429 during a triage batch. Tickets lost (target 0), failover time, quality delta, extra cost | 5.1 · CP-5 |
| G.4 | **Readout section "Two vendors, one box":** quality × cost × residency for Claude vs Gemini vs GB10 on W2 | 6.2 · CP-6 |

**Prices (checked 2026-11-30, re-checked at G.2):**

| Model | Input $/MTok | Output $/MTok | Batch | Free tier |
|---|---|---|---|---|
| `gemini-3.8-flash` | 0.75 → **1.50 from 2027-01-01** | 3.75 → **7.50** | −50% | Yes |
| `gemini-3.5-flash-lite` | 0.30 | 2.50 | −50% | Yes |
| `claude-haiku-5-5` | 0.10 | 0.50 | −50% | — |

At list prices Claude Haiku is the cheaper per-token vendor for W2; the bake-off decides on quality per dollar.
**Free tier (ADR-009):** Google may use free-tier content to improve its products, acceptable only because every ticket is synthetic.
The cost model always uses paid list prices. Separate Gemini cap: $10, gateway-enforced.

---

## 7. Risks
| Risk | Mitigation |
|---|---|
| Three cloud tiers collapse onto one local model; W4 (Opus-class) may not reach parity | Per-workload decision rule; hybrid is a legitimate outcome |
| One model on the GPU at a time: data generation, the target model and load tests can't overlap | GPU phases scheduled with PM approval; guards before every model start |
| Unified-memory over-commit hangs the box | util ≤ 0.6, pinned KV, mem-guard, one-model-guard, memory watchdog |
| Eval contamination (model-generated data) | Third-family generator, Gemini- and PM-authored subsets, reported per author group |
| FP8-MoE output varies across restarts | 3 repeats; report spread |
| Cloud spend | PM-set caps enforced in the gateway; spend logged per run; written estimate before each paid run |
| Prompt injection via ticket text triggers privileged tools | Approval tokens enforced in the tool executor (not in the prompt) + red-team suite S10 (hard gate) |
| Scope creep (6 workloads) | Checkpoints; the PM can cut a workload at any CP without breaking the rest |

---

## 8. Next step (awaiting PM)
1. ✅ PM 10% sample review: approved as is (2026-12-01).
2. On PM go-ahead: **step 2.2, the W6 knowledge pipeline** (CPU only, $0).
