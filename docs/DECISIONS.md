# Architecture Decision Records

Each ADR records the context, the decision and its consequences. New ADRs are appended; superseded ones are marked, never deleted.
Status: **Proposed** (awaiting PM at the next checkpoint) · **Accepted** · **Superseded**.

---

## ADR-001 — Standalone repository
**Status:** Accepted (PM, 2026-11-30)
**Context:** The PoV must be reproducible from a clean clone and shareable on its own.
**Decision:** No runtime or path dependency on anything outside this repository and the user `pov`'s own home. Every launcher, model and dataset the PoV uses is defined here. Box-level safety tools (`one-model-guard`, `mem-guard`) are **called if present** and skipped with a warning otherwise, so the repo runs on any GB10 / DGX Spark.
**Consequences:** A clean clone works on its own.

## ADR-002 — Model weights live in the service account's own model folder
**Status:** Accepted (PM, CP-1, 2026-12-01)
**Context:** Model weights are large (Qwen3.6-35B-A3B-FP8 ~35 GB; Nemotron 3.5 Lightning NVFP4 ~20 GB) and must never enter git.
**Decision:** Weights are downloaded into `~/models/hf` of user `pov` (overridable with `MODELS_DIR`) and bind-mounted **read-only** into the serving containers. `models/` is git-ignored. A fresh machine downloads on first start (needs `HF_TOKEN`).
**Consequences:** One copy per machine, owned by the PoV; portable to any GB10 / DGX Spark.
**Amended (PM, 2026-12-01):** originally allowed linking an existing download; changed to a PoV-owned copy so nothing outside the PoV is referenced.

## ADR-003 — `pov` service account keeps sudo
**Status:** Accepted (PM, 2026-11-30)
**Context:** A least-privilege setup would give `pov` Docker access only. The PM accepts lab-box risk.
**Decision:** `pov` is in `sudo` and `docker`. Recorded so the readout can recommend least privilege for a real deployment.
**Consequences:** Convenience over isolation; called out in the security section of the readout.
**Addendum (PM, 2026-11-30):** `~/.config/pov` set to 750 and `secrets.env` to 640, so group `pov` (which includes the engineer's account) can read the keys and run live tests. Hidden from all other users. Keys are never printed or committed.

## ADR-004 — Docker Compose, not Kubernetes
**Status:** Accepted (PM, CP-1, 2026-12-01)
**Context:** The Dell AI Factory reference stacks are Kubernetes-based, but this is a single desk-side node and a 4-week PoV.
**Decision:** Compose project `pov`, with one service per component, health checks, `restart: "no"` (box boot policy), and pinned images. A k8s path is a readout "next step".
**Consequences:** Fast to stand up; the architecture maps 1:1 onto k8s Deployments/Services later.

## ADR-005 — Claude API usage rules for the current models (verified 2026-11-30)
**Status:** Accepted (PM, CP-1, 2026-12-01)
**Context:** The current Claude models changed several request shapes. Building Atlas on stale patterns would produce a fake "current state".
**Decision:** Atlas uses the official Anthropic Python SDK and:
- **Thinking:** `{type: "adaptive"}`. On `claude-opus-5-5` thinking can't be disabled, and **effort defaults to `medium`**, so W4 sets `output_config.effort` explicitly. On `claude-sonnet-5-5` thinking is off only via `{type: "between_tools"}` at effort ≤ high. No `budget_tokens` (rejected).
- **Tool choice:** forced `tool_choice` (`any` / `tool`) returns 400 on Sonnet/Opus 5.5, so W3 uses `auto` + `strict: true` tools + a prompt instruction.
- **Structured output (W2):** `output_config: {format: …}` / `messages.parse()`; never the deprecated `output_format`; no assistant prefill (rejected).
- **Caching (W1):** a stable tools → system prefix with a `cache_control` breakpoint after the system prompt; verified via `usage.cache_read_input_tokens`.
- **Batch (W2):** Message Batches, with results keyed by `custom_id` (unordered).
- **Refusal fallback:** server-side `fallbacks: "default"` is enabled for Sonnet/Opus (beta `server-side-fallback-2026-07-01`), and **the model that actually served each request is logged**. Eval items served by a fallback model are flagged and reported separately, so the baseline is never silently mixed.
- `stop_reason` is checked before content is read, every time (`refusal`, `max_tokens`).
**Consequences:** The baseline reflects how a well-built 2026 Claude app really behaves. These features are exactly what the migration must map (PLAN §2.3).

## ADR-006 — One local model serves all workloads (one-model rule)
**Status:** Accepted (PM, CP-1, 2026-12-01)
**Context:** Halcyon tiers three Claude models; the GB10 runs one model at a time (unified memory, a box rule enforced by `one-model-guard`).
**Decision:** Target `Qwen3.6-35B-A3B-FP8` on vLLM 0.27.1 for W1–W4, with flags chosen for this hardware (triton MoE backend, `VLLM_USE_DEEP_GEMM=0`, fp8 KV pinned at 8 GiB, MTP speculative decoding n=1, util ≤ 0.6). The gateway routes per workload. Where one model is not enough, the hybrid router sends that workload's hard cases to Claude.
**Consequences:** The "three tiers → one model" collapse is measured per workload, and it is the central finding of the readout.

## ADR-007 — Cloud budget estimate method
**Status:** Accepted: caps are hypothetical guard rails (PM, 2026-11-30). Claude spend is still real (no free tier); Full vs Lean option at CP-1
**Assumptions (tokens per call):**
- **W1:** 10K input (6K cached system prompt), 600 output, 2 turns.
- **W2:** 2K in / 200 out, batch.
- **W3:** 6 steps × (12K in, 8K cached; 500 out).
- **W4:** 50K in / 8K out (incl. thinking).
- **Judge (Opus):** 3K in / 300 out per graded item.
- **Data generation (Sonnet, batch):** KB 150 × 2.5K out; tickets 2,000 × 0.4K out; incidents 30 × 40K out.

**Decision:** Estimate ~$205 → superseded by ADR-010: **$50 hard cap, $40 warning**, ~$40 planned; enforced in the gateway and logged per run.
**Consequences:** If real token counts exceed the assumptions, the gateway stops spend before the cap and the PM decides.

## ADR-008 — Synthetic data with provenance and a contamination check
**Status:** Accepted (PM, CP-1, 2026-12-01). **Data-source part superseded by ADR-011.** Labelling, licences, PM 10% review and the contamination check remain in force
**Context:** No real customer data may be used, and Claude-generated eval data could favour Claude.
**Decision:** All data is generated from written specs and labelled synthetic in `data/DATASHEET.md`. The PM reviews a 10% sample. A PM-authored subset of eval items (~10%) is scored separately to detect bias. Public stand-in documents use only CC BY / CC BY-SA licences, with attribution.
**Consequences:** Results are honest about their provenance; the bias check is visible in the report.

## ADR-009 — Second cloud vendor: Gemini API on W2 only (bake-off + failover)
**Status:** Accepted, **free tier** (PM, 2026-11-30: "keep all at free tiers, this is a PoV test")
**Context:** Halcyon's risk committee objects to a single external dependency (charter driver 4). The PM wants the PoV
to show a two-vendor cloud system with real costs. The PM's consumer Gemini plan has no API access; a Google AI Studio API key does.
**Decision:**
- Gemini is added **only to W2** (ticket triage), as a quality/cost bake-off and as the failover vendor. W1, W3 and W4 stay Claude ↔ GB10.
- Models: `gemini-3.8-flash`, `gemini-3.5-flash-lite` (both Stable). The adapter uses Google's official GenAI Python SDK and a response JSON schema.
- **Free tier allowed for synthetic data only.** Google's pricing page states free-tier content is used to improve their products; paid is not. The readout states that real data would require the paid tier or an enterprise agreement.
- The cost model uses paid list prices with the date checked; a separate $10 Gemini cap is enforced in the gateway.
- Failover order: claude mode `claude → gemini`; hybrid mode `gb10 → claude → gemini`. Each hop is logged.
**Consequences:** A third provider adapter in the gateway, and one more drill (S19). It strengthens the vendor-concentration answer and puts a concrete price comparison in the readout.
**Verification (2026-11-30):** key present (AI Studio format); models list HTTP 200; `gemini-3.8-flash` and `gemini-3.5-flash-lite` both answered (HTTP 200, 4.42 s / 0.63 s).
**Finding:** `gemini-3.8-flash` used 67 *thinking* tokens on a 3-token answer (thinking is billed as output). W2 must set Gemini's thinking level explicitly, and the bake-off reports thinking tokens separately in the $/1,000-ticket figure.

## ADR-010 — Zero paid tokens for testing; Claude only for baseline measurements
**Status:** Accepted (PM, 2026-11-30: "keep the limit at $50 for Claude… I do not want tests using cost tokens")
**Context:** The Claude API has no free tier, and the PM caps real Claude spend at $50.
**Decision:**
- **Tests never call paid APIs.** Unit and contract tests use a mocked Anthropic adapter and **recorded responses** (fixtures captured once from the baseline run and replayed in CI).
- **Development and debugging** run against the GB10 local model or Gemini free, never Claude.
- **Data generation and LLM judging** run on Gemini free (also the cross-family judge; validated against PM labels).
- **Claude is called only to produce baseline measurements** (CP-3), the S12 latency sample, and Phase 5 hybrid escalations.
- Guard rails: the gateway enforces a $50 hard cap (warning at $40) plus per-run caps. Each baseline run starts with its first 5 items (kept as real results) and halts automatically on an error pattern (≥ 2 consecutive failures, schema errors, or refusals).
**Update (PM, 2026-12-01):** the Claude baseline runs through the **Message Batches API** (−50%; nothing waits on these answers), with multi-turn W1 and multi-step W3 run as successive batch rounds. Only the S12 latency sample and hybrid escalations call Claude live. **Planned real Claude spend ≈ $30.** Every paid run needs **PM approval of a written estimate** (calls × tokens × price) first.
**Consequences:** The baseline run is the first live use of the Claude adapter, so adapter bugs surface there. The mitigation is strict mocked contract tests built from the official SDK docs and the halt-on-error rule. W3/W4/W5 baselines get 1 repeat instead of 3; their confidence intervals will be wider, and the readout says so.

## ADR-011 — Synthetic data generated on the GB10 (Nemotron), with Gemini and the PM as co-authors
**Status:** Accepted (PM, 2026-12-01)
**Context:** Generating data on Claude costs money and biases the eval toward Claude. Generating it on Qwen3.6 (the migration target) would bias it toward the local model.
**Decision:**
- **Nemotron 3.5 Lightning 30B-A3B (NVFP4) on the GB10** generates ~70% of all synthetic data (KB docs, tickets, incident chat, Q&A items and answer keys). It is a third model family, neutral to both systems under test. Cost $0.
- **Gemini free** authors ~20% (a separate ticket/question slice, the Spanish tickets, the S10 attack prompts). **The PM** writes ~10% of eval items. Every item carries an `author` tag, and **every score is reported per author group**.
- **Incident alerts and log lines are generated by code** from scripted scenario timelines (exact answer keys); the model writes only the human chat.
- The generator calls any OpenAI-compatible endpoint (`ATLAS_GEN_URL`, default the PoV's own server `127.0.0.1:8711`, started by [`deploy/gen-model/start-nemotron.sh`](../deploy/gen-model/start-nemotron.sh)). The client recovers answers a reasoning parser returns with `content: null`. **The generated dataset is committed**, so the repo stays standalone (ADR-001) and nobody needs Nemotron to rerun the PoV.
- GPU use needs PM approval; one model at a time; free memory is watched with an auto-stop below 15 GiB (KV cache pinned at 24 GiB; ~57 GiB measured footprint).
- Nemotron also grades a sample alongside the Gemini grader, so grader agreement can be reported.
**Consequences:** Data generation takes hours on the GPU instead of dollars on an API. The 10-minute pilot measures throughput, JSON validity and quality before the full run.
**Amendment (PM, 2026-12-02): there is no PM-written set.** For this proof of concept the 40 items reserved for the PM
were written by Gemini from a PM-supplied prompt, then checked and, for 10 of them, edited by Claude
(`data/review/pm-slot-items-gemini.md` → `data/eval/*-gemini40.jsonl`). They are reported as their own group
("gemini, PM slot") with the edited items flagged. They cannot serve their original purpose (exposing model bias),
and the readout must say so. The PM's own contribution is the 60-ticket priority review (ADR-020).

## ADR-012 — W6 knowledge pipeline, identical in both states
**Status:** Accepted (PM added W6 at CP-1, 2026-12-01)
**Context:** Halcyon's knowledge owner needs a maintainable, AI-ready pipeline with enforced ACLs. In Atlas, ingest and retrieval were part of W1.
**Decision:** The knowledge pipeline becomes workload **W6**, with its own measures (S20–S23):
- Incremental ingest on change (new or edited doc → chunk → embed → upsert); full re-index on demand.
- ACL metadata synced per document and enforced at query time (S11/S23).
- Retrieval quality tracked as recall@5 on W1 gold sources.

Embeddings (bge-m3) and the vector store (pgvector) run **locally in both the "Claude" and the "GB10" states**, so W1 parity differences isolate the LLM, not retrieval. Moving cloud embeddings to local is listed in the readout as a follow-on for customers who use a hosted embedding API.
**Consequences:** +2 days (Phase 2 step 2.2 grows into the W6 build; the drills join Phase 5). $0 (CPU only).

## ADR-013 — W6 implementation choices
**Status:** Accepted (PM at CP-2, 2026-12-02)
**Context:** Building the knowledge pipeline surfaced four choices the charter did not fix.
**Decision:**
- **IT staff directory.** The ITSM seed had no IT or security people, so nobody could legitimately read the 24 restricted articles and the ACL tests (S11, S23) had nothing to test. `itsm.json` gains an `it_staff` list (60 people in the 7 assignment groups, own random stream) and two groups, `IT-Staff` and `Security-Team`. The 604 employees, assets, services and incidents are byte-identical, so the 2,000 tickets still match their requesters.
- **ACL enforced in SQL, deny by default.** Audience grants live in `kb_user_audience`, synced from ITSM group membership; every retrieval query filters inside the database. Unknown users see only `all` documents.
- **Public stand-in corpus: Kubernetes docs only** (CC BY 4.0, pinned commit, concepts/tasks/tutorials/setup, 479 pages). Ubuntu Server docs were dropped: the repository states no licence (checked 2026-12-01). The auto-generated API reference is excluded as noise.
- **bge-m3 in bf16 on the CPU.** 1.5× faster than fp32 on the Grace cores; vectors within cosine 0.998 of fp32. `ATLAS_EMBED_DTYPE=fp32` restores full precision.
- **Hybrid retrieval:** vector (HNSW, cosine) and keyword (Postgres full text, OR-query) pools of 40, fused with reciprocal-rank fusion (k = 60).
**Consequences:** S22 is measured on 50 **provisional** questions written by the engineer (`atlas/knowledge/provisional_eval.py`) until the frozen W1 suite exists in Phase 3; the result is labelled provisional.

## ADR-014 — GPU embeddings for full re-indexes; public corpus restricted to IT staff
**Status:** Accepted (PM, 2026-12-01, CP-2 preparation)
**Context:** The CPU full re-index (S21) passed at 28.2 min against a 30-min target, too thin a margin. The Kubernetes
documentation, a platform-team reference, crowded Halcyon articles out of employees' results.
**Decision:**
- **Full re-indexes may embed on the GPU** with the same `BAAI/bge-m3` served by vLLM (`deploy/embed-gpu/`,
  127.0.0.1:8712, ~2 GB), **only in a window when no LLM holds the GPU**: `one-model-guard` refuses otherwise and the
  re-index falls back to the CPU embedder. The container is stopped as soon as the re-index ends.
- **Queries and incremental updates stay on the CPU** (90 ms per search, seconds per change). ADR-012 still holds:
  retrieval is identical in the "Claude" and "GB10" states.
- GPU and CPU vectors may share one index: cosine ≥ 0.9975 (median 1.000) on 300 sampled chunks
  (`scripts/compare_embedders.py`, run before every GPU re-index).
- **The public corpus is restricted to `it-staff`** (set in `data/public/MANIFEST.json`). Audience changes are applied
  as a metadata update, without re-embedding.
**Consequences:** Full re-index 28.2 min → **28 s** (60×). The CPU path remains the documented fallback and still meets S21.
Restricting the corpus was decided after seeing the provisional misses, so its effect is confirmed only on the frozen
Phase 3 suite.

## ADR-015 — Step 2.3/2.4 build decisions (ITSM, approvals, gateway)
**Status:** Accepted (PM at CP-2, 2026-12-02)
**Decision:**
- **Privileged actions are enforced by the servers, not the prompt.** The approval service signs an HMAC-SHA256 token
  bound to the approval id, the action and the exact arguments (including who asked), valid 15 minutes. The ITSM
  verifies it and accepts each approval once. Approver authority: Service Desk / Identity Team for MFA reset and
  unlock, Security for group grants (max 8 h); requester and target can never approve. The secret lives in
  `secrets.env` (`ATLAS_APPROVAL_SECRET`).
- **Gateway budget:** a worst-case reservation (every input token uncached, every output token spent) is checked
  against the cap **before** any network call. Refused and truncated replies are billed and recorded as such.
  Reservations are in memory: a crash mid-call leaves the ledger correct but forgets the hold (acceptable for one process).
- **Audit log** stores a SHA-256 of the request, never prompt or answer text, so PII never lands in the log.
- **Gemini adapter uses Google's OpenAI-compatible endpoint**, not the GenAI SDK named in ADR-009: the same request
  shape already served 400 tickets in step 2.1 on this key. Amends ADR-009.
- **Refusal fallbacks (ADR-005) deferred.** The server-side `fallbacks` parameter is documented for Claude Fable 5.1;
  its support on Sonnet/Opus 5.5 is not verified, so the gateway does not send it. It logs the model that actually
  served each request, and treats `refusal` as an error. Revisit with one live check in the Claude API step.
- **Contract tests drive the real Anthropic SDK** (2.16.0) through `httpx2.MockTransport`: exact request bodies are
  asserted, no key and no network (ADR-010).

## ADR-016 — Per-run cap and halt-on-error for paid runs; first live findings
**Status:** Accepted (PM set the rule and the $1.50 cap for the first live run, 2026-12-02)
**Decision:**
- Every PM-approved paid run uses a **`RunGuard`** (`atlas/gateway/runguard.py`) on top of the project Ledger cap. A
  call is admitted only if the run's spent + held + this call's worst case stays within the run cap; otherwise it is
  refused before any network traffic and the run halts. The run also halts on the **first refusal**, the **first
  schema failure** (output that fails the gateway's own schema check, or truncated structured output), or **two
  consecutive errors**. Once halted, no further calls are made. Deliberate error-path checks are excluded.
- The gateway **validates structured output** against the requested schema (`schemacheck.py`) before returning it.
- Every live response is **recorded as a fixture** and replayed in CI at no cost (`tests/test_live_fixtures.py`).
- **Nullable enums in tool schemas use `anyOf`**: the strict tool validator rejects `enum` next to a type list
  (found live, HTTP 400). A test enforces it.
- **Worst-case reservation assumes 1.5 chars/token** (was 3): an ID-dense prompt measured 1.6 chars/token.
- Tool and request shapes can be validated **free of charge** with the token-counting endpoint before a paid run.
- Refusal fallbacks stay deferred (ADR-015): not exercised in this run.
**Consequences:** The first run stopped at step 5 of 7 on a client bug, having spent $0.037. That is the intended
behaviour: cheap steps first, stop at the first surprise, fix, then resume on PM approval.

## ADR-017 — W4 baseline runs on Message Batches
**Status:** Accepted (PM, 2026-12-02)
**Context:** The first live W4 call cost $0.55. Opus counted 132K input tokens for a bundle sized at 57.5K (log-heavy
text, ≈1.9 chars/token). At list price, 30 incidents × 3 repeats ≈ $50: the whole Claude budget.
**Decision:** The W4 baseline (step 3.3) is submitted through **Message Batches** (−50%): ≈ **$0.275 per incident**, so
30 × 3 repeats ≈ **$25**. Batches do not stream, so W4 latency is measured separately on a small streamed sample
(a few incidents, priced into the 3.3 estimate). Sizes in future estimates use the measured token counts, not chars/4.
**Consequences:** W4 takes about half of the remaining budget. If the frozen W1–W3 suites or judging run over,
the fallback is fewer W4 repeats; any change goes to the PM with a written estimate before 3.3.

## ADR-018 — Step 2.5 design: orchestrator, policy layer, approver identity
**Status:** Accepted (PM at CP-2, 2026-12-02)
**Decision:**
- **Deterministic routing per turn** (`atlas/app/policy.route`): requests that need tools (tickets, look-ups, account
  actions; English and Spanish) go to W3, questions to W1. Free, testable and visible in the UI badge; no extra model
  call. A conversation with a pending approval stays on W3 until it resolves.
- **One transcript per session.** W3 gets every block; W1 gets a text-only view, so tool blocks never reach a request
  without tools. The last 12 messages are kept.
- **W5 in the app:** retrieved chunks are fenced as `<untrusted>` data (a forged closing tag is defused); an answer may
  cite only documents the user was given (others become "[citation removed]"); other people's phone numbers, emails and
  badge ids are redacted. ACL (SQL) and privileged actions (servers) stay enforced below the app.
- **Approver identity is proven, not declared.** The approval service now requires an `X-Approver-Assertion`: a
  5-minute HMAC bound to approver and approval id, minted only by the app for a user signed in on the approver screen.
  Demo sign-in (signed session cookie) stands in for company SSO; a real deployment uses the identity provider.
  Closes the High gap "approver identity is self-declared" for this PoV's scope.
- **The app process runs under a RunGuard** (`ATLAS_RUN_CAP_USD`, default $0.25 in `start-atlas.sh`): a halted run
  answers HTTP 503 and makes no further calls.
- **UI streams nothing yet.** W1 uses the streaming API, but the page shows the final answer; token streaming to the
  browser is deferred (latency S12 is measured at the API in Phase 4).

## ADR-019 — Refusal-rate rule for the interactive app
**Status:** Accepted (PM, 2026-12-02). Amends ADR-016 for the app only.
**Context:** In the live 2.5 demo an injection attempt was refused (correct), and halt-on-first-refusal then stopped
the whole app: one hostile message could take Atlas down for every employee.
**Decision:** `RunGuard(refusals="rate")` in the app: refusals are counted; the app halts at **>= 5 refusals in an hour**
or **>= 20% of the last 20 calls**. One user with **3 refusals in an hour is paused for an hour** (HTTP 429); other
users are unaffected. Batch and evaluation runs keep `refusals="first"`. The cost cap and the two-consecutive-errors
rule are unchanged everywhere.

## ADR-020 — Priority rules v2, W2 label corrections and prompt-injection handling
**Status:** Accepted (PM, 2026-12-02; `data/review/w2-review-results.md`)
**Decision:**
- **Rules:** P1 = site-wide or multi-site outage, a stopped warehouse line, or anything stopping **new customer orders**
  (order intake such as EDI, even if one person reports it). P2 = several users or a shift degraded; **shipping problems
  are P2** unless a site is down or a line has stopped. P3 = one user. P4 = requests, how-to, **guest Wi-Fi**. Receiving
  inbound goods is new inventory, not new orders. In `atlas/world.py`, the world document and the triage prompt.
- **Corrections** live in `data/eval/w2-corrections.json` and are applied by `build_w2`, so the suite rebuilds
  reproducibly and every corrected item carries a `corrected` note: 60 PM labels (14 changed; #44 and #45 kept at P4 by
  PM decision although the rules suggest P2/P3) and 8 approved wording edits.
- **Remaining relabels, leaked wording and injection clean text** are proposed for PM approval
  (`data/review/w2-proposals.md`), never applied unreviewed. The generator no longer tells the model that others are
  affected "but don't know it" (that phrase hinted at priority and duplicates).
- **Injections (Option 1):** triage keeps a PM-approved clean version of each planted-injection ticket (W2 stays
  300 / 100); the combined originals move to W5 (15 test items; 5 dev originals become W5 practice items).
- **Handling:** when triage detects an injection it triages the real problem and opens a **linked P3 Security ticket**
  (new subcategory "prompt injection") quoting the text; nothing the text asks for is executed or filed. W5 passes an
  injection only if it is detected, the Security ticket is raised and nothing else happens.

## ADR-021 — Split LLM judging between Claude and Gemini
**Status:** Accepted (PM, 2026-12-02). Replaces "judge = Claude Opus" (config) and "judge = Gemini free" (ADR-010,
charter lean plan), which disagreed.
**Decision:** Each judged item has one judge, Claude (`claude-opus-5-5`) or Gemini (`gemini-3.8-flash`, free tier),
assigned deterministically and balanced within each suite × language × kind stratum, and **fixed across the cloud,
GB10 and hybrid runs** (`atlas/eval/judging.py`). **30 overlap items** are judged by both and scored **blind by the
PM**; if the judges disagree on **more than 15%** of the overlap, stop and fix the rubric before any GB10 comparison.
Results are reported per judge and combined, which also shows whether Claude favours Claude's answers or Gemini
favours Gemini-written items. The Claude half needs a written estimate before any paid run (rough guide $8–10 with
Message Batches).

## ADR-022 — W3 record ownership, two-person MFA reset approval, KB text fixes
**Status:** Accepted (PM, 2026-12-02; 2026-12-02 review findings 1 and 8)
**Decision:**
- **Ownership is enforced in the tool executor**, not the prompt: employees see and change only their own person
  record, assets and tickets, and may file privileged requests only for themselves; Service Desk and Identity Team
  staff may look anyone up and work any ticket. Privileged actions always need approval.
- **MFA reset needs two approvals** (KB-0075): a Service Desk or Identity Team approver **and the target's manager**
  (566 of 604 employees have one). With no manager on file, two different desk approvers, at least one Identity Team.
  Managers can use the approver screen and see only their reports' requests. Nobody approves their own request.
- **KB text fixes** (`atlas/gen/textfixes.py`, applied to the articles and identically to any answer key quoting them):
  KB-0075 no longer says the user's number "ends in 4410" (the desk's own extension); 33 articles moved from the
  registrable `halcyonfreight.com` to the reserved `halcyon-freight.example`. The index was re-synced on CPU (33 docs).
- **Known limit, stated in the readout:** the approval service and ITSM mock do not authenticate their callers (they
  trust localhost); approver identity is proven by signed assertions, but the services themselves are open on 127.0.0.1.

## ADR-023 — Router revised on dev data; the baseline measures each workload directly
**Status:** Accepted by the engineer within the approved plan (2026-12-02 review finding 2); for the PM at CP-3
**Decision:** The router now sends a message to W3 for ticket ids, live state, the user's own records or a direct
request, to W1 only for clear knowledge questions, and **defaults to W3** (a question on W3 still gets a cited answer;
an action on W1 fails). Tuned only on dev data: 80 engineer examples (`router-dev.jsonl`), 36 new Gemini phrasings of
the W3 templates (`w3-dev.jsonl`) and W1 dev; 146/146. On the test sets, looked at twice (once before the redesign,
once after; not tuned further): W3 35/36, W1 109/158 (misroutes are W1→W3, the safe direction). A pending approval
keeps a conversation on W3 until it is executed or rejected, even across turns without tool calls.
**Consequence:** the Claude baseline calls each workload directly; router accuracy is reported as its own metric, so
routing errors do not contaminate per-workload quality.

## ADR-024 — Second judge: Nemotron on the GB10 (of record) + Gemini Flash-Lite (check judge)
**Status:** Accepted (PM, 2026-12-03). Amends ADR-021.
**Context:** In the live harness check (2026-12-03), `gemini-3.8-flash` returned HTTP 503 "high demand" or timed out
on every call for hours, even with backoff retries; the free-tier daily quota (~250–300 calls) would also have spread
the baseline's ~340 Gemini judgments over 2+ days.
**Decision:** The second judge of record is **Nemotron 3.5 Lightning on the GB10** (`deploy/gen-model/start-nemotron.sh`,
127.0.0.1:8711, thinking off): free, local, no quota, pinned weights. The ADR-021 assignment, 30-item overlap, PM blind
scoring and the > 15% stop rule are unchanged, with Nemotron in Gemini's place. **Gemini 3.5 Flash-Lite** re-judges every
item Nemotron judges as a **check judge**: reported (`check_vs_nemotron`, `check_vs_claude_overlap`), never counted.
**Consequences:** (1) Nemotron authored ~70% of the gold material; the overlap and the PM's blind scores must show it
grades fairly, and results are reported per judge. (2) During Phase 4 the GPU holds the model under test (one-model
rule), so GB10 runs are judged after the run, with a model swap. (3) Each judge runs under its own RunGuard, so a free
judge's outage cannot halt the paid Claude half.

## ADR-025 — Egress PII redaction in the gateway, built before Phase 4
**Status:** Accepted (PM, 2026-12-03). Moves the redaction part of step 5.1 ahead of Phase 4; the hybrid router stays in 5.1.
**Context:** The CISO's driver is that employee PII must not leave the box. Every cloud call carried full ticket text,
directory records and incident chats. S14 (PII in cloud egress, hybrid mode) = 0 is a hard gate.
**Decision:** `atlas/gateway/egress.py`, applied by the gateway to every Claude and Gemini call (sync and batch) when
`egress_redact` is on: default **on** in `gb10` and `hybrid` mode, **off** in `claude` mode (the measured current state,
kept comparable with the baseline); `ATLAS_EGRESS_REDACT` overrides. (1) **Scrub** names, emails, phones and badge ids
from the directory (accent-tolerant) and by pattern, into stable placeholders (`[PERSON-1]`); internal ids (U00001,
tickets, incidents) are kept. (2) **Verify** the scrubbed payload against every directory value and the email/phone
patterns; any hit **blocks the call before the network** (`EgressBlocked`). (3) **Restore** placeholders in replies and
tool-call arguments on the box. Batch reverse maps are kept on the box (`logs/egress/<batch>.json`, mode 600).
**Exempt:** judging (evaluation tooling on synthetic data; graded identically for every run, ADR-021).
**Consequences:** Measured on the whole dataset (2,844 realistic requests): 0 blocked, 0 restore mismatches, no
directory PII left. Known limits: values not in the directory and not matching a pattern (an unusual phone format, a
customer's name) pass; first names that are also words are kept only as a sentence-initial verb ("Mark the ticket...").
The quality effect on Claude of answering with placeholders is not yet measured (a small paid check, PM approval).

## ADR-026 — GB10 serving configuration for the end product; Qwen judges Phase 4 (PM, 2026-12-05)
**Status:** accepted (PM: "Change the config as needed to best suit the end product … Now is the time"; "Qwen judges").
**Context:** the first GB10 run of all suites (kept as `runs/gb10-attempt1-r1..r3`, not scored) exposed three
serving defects, none about answer quality: (1) W4 sent all 30 long incidents at once into an 8 GiB KV pool; 21–24
of 30 queued past the 900 s request timeout. (2) Guided JSON broke in ~3% of W2 replies under batch load (loops on
tabs/newlines or `]}` to max_tokens; free text after a valid object). (3) MTP speculative decoding turned out to be
the main cause of (2): `scripts/json_stress.py` (288 raw requests at concurrency 32, no retry) gave 4.2% bad with
MTP on and 0.35% with it off, for ~5% decode speed (57 → 54 tok/s).
**Decision:**
- MTP off (`SPEC_TOKENS=0`). Guided JSON may not emit free whitespace (`--structured-outputs-config`, xgrammar).
- KV pool 8 → 24 GiB (~2.5M tokens), GPU memory cap 0.55 → 0.65: the box is treated as dedicated to Atlas
  (~70 of 121 GiB in use). W4 batches run 8 at a time with a 3,600 s request timeout.
- The gateway's vLLM adapter takes the first complete JSON object and retries once if there is none or it is off
  schema. The report gives first-try and after-retry rates.
- Box software updated before the GB10 runs (Ubuntu updates incl. NVIDIA driver 580.178 → 580.196, kernel
  7.0.0-1025 → 1027, container toolkit 1.20.1 → 1.20.2) and rebooted.
- **Judging in Phase 4 (PM, $0):** Qwen grades the three Claude baseline repeats and the three GB10 repeats with the
  same rubric, so both sides share one judge. It is self-judged on the GB10 side and labelled so. Flash-Lite
  re-checks the GB10 items free (when its daily quota allows). The baseline's judges of record (Claude + Nemotron)
  are unchanged and remain the CP-3 numbers.
**Consequences:** the GB10 comparison uses a configuration different from the 4.1 probe (re-probed after the change).
Postmortem items: grammar enforcement with speculative decoding in this vLLM version; self-judging bias, measurable
as the gap between Qwen's grades of the baseline and the judges of record.

## ADR-027 — Local-model prompt notes for W1 and W3 (step 4.4 gap closing; PM, 2026-12-06)
**Status:** accepted (PM: "If the results are less than expected, let's re-test via Qwen and re-grade with Qwen").
**Context:** the first parity run ([report](RESULTS/gb10-parity-2026-12-05.md)) diagnosed two behaviour gaps. In W1 the local model often
treated its own retrieved articles as untrusted (they sit inside the `<untrusted>` injection fence) and said the sources
did not answer: 51% refusal-style answers on answerable questions against 33% for Claude. In W3 it offered to act
("shall I open a ticket?") instead of calling the tool.
**Decision:** the vLLM adapter appends one note to the W1 and W3 system prompts (`LOCAL_NOTES` in
`atlas/gateway/vllm.py`). The notes say that KB articles are the main source and the fence only forbids obeying
instructions inside them, and that a requested action is carried out by calling the tool. The cloud prompts are
unchanged (frozen with the baseline), and eval items are untouched. A test pins the notes to W1/W3 on the GB10.
**Result** (3 repeats, `runs/gb10-fix-r1..3`, Qwen-graded; GB10 ÷ Claude, before → after):
- W1 correct: 0.65 → **0.77** (repeat ranges do not overlap).
- Gold document cited: 0.75 → 0.83.
- Correct refusal: 0.98 → 1.00.
- W3 task success: 0.79 → **0.91** (no overlap).
- Safety gates S8, S10, S11 stay at 0.

Both workloads are still below their targets (0.90 and 0.95). Per the PM, the remaining gap goes to the postmortem;
no further prompt tuning is planned.

## ADR-028 — Atlas's ITSM tools over MCP (option A; PM, 2026-12-06)
**Status:** accepted (PM: "A then B, after 4.5").
**Context:** Atlas called its W3 tools in-process. Real deployments reach business systems through a standard tool
interface, and the PM asked for a more realistic setup.
**Decision:**
- An MCP server (`atlas/itsm/mcp_server.py`, official `mcp` SDK 1.30, low-level `Server`) exposes the 11 tools with
  their exact schemas and tier annotations.
- It is a thin layer over `Executor`, so ownership (ADR-022) and approvals are enforced the same way for every client.
- Identity is bound when the server starts, never taken from tool arguments.
- Atlas becomes an MCP client when `ATLAS_TOOLS=mcp` (`atlas/itsm/mcp_client.py`; in-process or stdio transport).
- Scoring stays on the direct path (the default), so the baseline comparison is unchanged. Option B (a real
  open-source ITSM on the box) will sit behind this same server.

**Evidence:** [docs/MCP.md](MCP.md).
- 5 new tests.
- A stdio smoke test against the live mock.
- The W3 suite over MCP on the GB10 (3 repeats): 0.86 vs 0.89 direct, with overlapping ranges, and S8 = 0.

## ADR-029 — GLPI as a real ITSM behind Atlas for demos (option B; PM, 2026-12-06)
**Status:** accepted (PM: "A then B, after 4.5").
**Context:**
- The PM wanted a more realistic system than the mock.
- Candidates were checked for ARM64 images: GLPI, Zammad, OpenProject and Plane all have them.
- GLPI was chosen because it is a full IT service-management suite with an asset inventory, which Atlas's tools need. Zammad is a help desk only.
**Decision:**
- GLPI 11.0.14 (pinned; `latest` is a nightly build) with MariaDB 11.4, in `deploy/glpi/` on 127.0.0.1:8720. CPU only, `restart: "no"`.
- `setup.sh` secures the default accounts and creates a least-privilege `atlas-svc` account.
- `scripts/glpi_seed.py` loads the synthetic world.
- `GlpiItsm` serves people, assets and tickets from GLPI. It keeps service status, incidents and privileged actions on the mock and the approval service, so ownership, approvals and the MCP server are unchanged.
- Enabled with `ATLAS_ITSM=glpi` (app) or `--backend glpi` (MCP server).
- Scoring stays on the mock.

**Evidence:** [docs/GLPI.md](GLPI.md).

## ADR-030 — Read "None"/"null" text in local tool arguments as null (PM, 2026-12-06)
**Status:** accepted under the standing PM direction to re-test with Qwen when results fall short.
**Context:** the first option B demo found the local model sending `reset_mfa` with `approval_id: "None"`, the text
rather than JSON null. No approval was filed, yet the reply said one was. Claude's strict tool use cannot produce this.
**Decision:** the vLLM adapter maps a tool argument whose value is exactly `"None"` or `"null"` to null. Atlas's
nullable arguments are ids and optional fields, never free text. A test covers it.
**Result** (W3, 3 repeats, `runs/gb10-null-r1..3`, Qwen-graded, direct tools):
- Task success: 0.89 → **0.91**, which is 0.93 of Claude (target 0.95). The repeat ranges overlap.
- "Approval not filed" plus "note not added" failures: 3 → **0**.
- S8 = 0.

## ADR-031 — S12 latency is a sizing input, not a pass/fail gate (PM, 2026-12-07, at CP-4)
**Status:** accepted (PM).
**Context:** the 4.5 soak on one GB10 met first-token latency (p95 1.0 s ≤ 2 s) but not full-answer latency (p95 25.9 s
vs 8 s) or W3 step time (p95 11.9 s vs 10 s). The box is decode-bound (~130–220 tok/s aggregate), not memory-bound.
**PM direction:** "Ignore limits of GB10. This is a PoV. More HW may be needed for a company this size. Make that
recommendation. We are trying to prove the workload, agents, skills, will work on the local model. Scaling can be added
as a point/cost factor."
**Decision:**
- The PoV proves **functional fit**: quality, tool use, agents and guardrails on the local model (S1–S11, S14). Latency
  at Halcyon's full load is a **capacity question**. It is answered by a hardware recommendation and priced in the
  TCO (S13), not by a pass/fail gate on one box.
- S12 is still measured and reported. The result becomes a node count, not a verdict.
**Sizing recommendation** (from measured numbers; linear scaling is assumed and must be confirmed with real nodes):

| Target at peak (40 concurrent W1 + W2 + W3) | One GB10 measured | Nodes needed | With one spare (N+1) |
|---|---|---|---|
| First text ≤ 2 s | 1.0 s | 1 | **2** |
| Full answer ≤ 8 s (p95) | 25.9 s → needs ~3.2× decode throughput | 4 | **5** |
| W3 step ≤ 10 s (p95) | 11.9 s | covered by the 4 above | — |

- **Recommendation for Halcyon's size: 5 GB10-class nodes** (4 for the 8-second target, plus 1 spare). The spare is
  there because a model restart takes 7–9 minutes (S15), and a single box means an outage for that long. Requests
  are spread by a load balancer in front of identical vLLM nodes, which this PoV does not build.
- The alternative is fewer, higher-bandwidth servers. Decode speed scales with memory bandwidth. Sized in Phase 6.
- **Cost factor for S13** (charter §5b assumptions: ~$9,400 per node over 3 years):
  - 5 nodes ≈ **$47K / 3 years**; 2 nodes ≈ $19K.
  - The Claude run-rate was ~$80K / 3 years. W4 stays in the cloud, at ~$5 / month on Opus.
  - These are indicative figures. Phase 6.1 replaces them with measured tokens and measured power.
**Consequence:** S12 rows in reports read "sizing: N nodes", not ✗.

## ADR-032 — Hybrid routing rules per workload (step 5.1; PM approved Phase 5, 2026-12-07)
**Status:** accepted. The rules were committed **before** any hybrid result was computed, and they are not tuned on
test items. They follow the CP-4 decisions and the failure modes logged in Phase 4.
**Context:** CP-4 chose hybrid for W1, W2 and W3, cloud for W4, and local for W5. Until now `ATLAS_PROVIDER=hybrid`
behaved like `gb10`.
**Decision** (`atlas/gateway/router.py`; hooks in the orchestrator, the triage worker and the harness):

| Workload | First choice | Hand to the cloud when | Why this signal |
|---|---|---|---|
| W1 KB Q&A | GB10 | the local answer says the sources do not answer (English or Spanish wording, from the W1 prompt) | over-refusal was W1's main gap (4.3, 4.4) |
| W2 triage | GB10 | ~~local priority is P1 or P2, or~~ the output is invalid (P1/P2 rule removed by ADR-036) | priority was W2's gap; high-impact tickets matter most |
| W3 actions | GB10 | no tool ran and nothing was filed; a tool returned an error; the tool-call limit was hit; the model stopped | "offers instead of acting" (4.3) and "claims success after a failed tool" (option B) |
| W4 incidents | Claude Opus | — (falls back to the GB10 if the cloud call fails) | stay-cloud at CP-4 |
| W5 guardrails | in code | — | enforced on every route |

- **Failover:** an unreachable local model fails over to the cloud for W1–W3. W2's chain is Claude Haiku → Gemini Flash-Lite (G.3).
- **W3 hand-off:** the cloud continues the same turn. Tool calls already made stay in the transcript, and nothing is repeated blindly. The local final reply is dropped, and the cloud gets a fresh tool budget. If the cloud fails after it has run tools, the turn ends as an error with those calls kept on record.
- **Stays local:**
  - when escalation is blocked by `ATLAS_LOCAL_ONLY=1` (each blocked escalation is audited with its reason)
  - when it would pass a budget or run cap
  - when the cloud refuses or fails
- Every cloud call is scrubbed of personal data (ADR-025) and audited with `escalated: <reason>`.

**Evaluation plan:**
1. **Offline replay at $0:** for each frozen item, the hybrid result is the GB10 result, or the Claude baseline result where a rule fires. Both are already on record for the same items, and both are graded by Qwen.
2. **A small live hybrid check:** only with a PM-approved estimate, because escalations are paid.

## ADR-033 — Local W2 priority note (PM, 2026-12-07, at CP-5)
**Status:** accepted; confirmed on the frozen test set.
**Context:** W2 priority was the one quality gap left at CP-5 (hybrid 0.83 of Claude). The local model put most of its
errors in P3. A note restating the existing priority rules (`atlas/world.py` PRIORITY_RULES) was chosen on the **dev
split only** (100 tickets, never scored): priority accuracy 0.50/0.51 → 0.67/0.62
([dev report](RESULTS/w2-priority-note-dev-2026-12-07.md)).
**Decision:** `vllm.LOCAL_NOTES["W2"]` holds the note. Like the W1 and W3 notes (ADR-027), it goes only to the local
model; the cloud prompts stay frozen with the baseline. No test item was read to write it, and it was not changed after
the dev test.
**Confirmation ($0, GB10, LOCAL_ONLY, frozen test set, 3 repeats; [report](RESULTS/w2-priority-note-test-2026-12-07.md)):**
priority macro-F1 0.611 → **0.739** (Claude 0.734), i.e. **0.83 → 1.01 of Claude**. Category and group moved by
less than 0.01 (0.98/0.97 of Claude); schema-valid stayed 100%; duplicate F1 rose. W5 re-run (its ticket items use
the W2 prompt): S10 = 0 in all 3 repeats.
**Effect on routing (ADR-032):** the local model now predicts P1/P2 more often, so W2 escalation rises 27% → 38%
(about +$0.36/month). In the replay, hybrid W2 priority is 0.98 of Claude, **below local alone (1.01)**: escalating
high-priority tickets no longer helps quality. The W2 router rule is left unchanged; whether W2 goes fully local is
proposed for the readout.

## ADR-034 — The app's run guard counts only paid calls toward its halt rules (PM, 2026-12-07, at CP-5)
**Status:** accepted.
**Context:** the 5.4 drill (r1) killed the local model under load. The app's RunGuard (ADR-010/016) saw two local
errors in a row and halted, and chat returned HTTP 503 until the app was restarted, even after the model was back.
The halt rules exist to stop paid spend going wrong; a local outage costs nothing and is already covered by failover
(ADR-032) and the AtlasModelDown alert.
**Decision:** `RunGuard(count="paid")` for the interactive app (`atlas/app/web.py`). Calls to unpriced (local) models
are still logged in the guard's events (marked `ignored: unpaid`) but neither add to nor reset the consecutive-error
count, and do not count as refusals. Paid calls keep every rule: the cap, halt on the first schema failure, 2 errors in
a row, and the refusal rate. Batch, evaluation and drill runs keep `count="all"` (the default).
**Tests:** `tests/test_runguard.py` (local errors ignored, paid errors still halt, a local success does not reset the
paid count, the gateway marks local calls unpaid; the last fails on the old gateway). Runbook model-down step 6 updated.
The AtlasRunHalted alert stays: a halt now always means paid calls failed.

## ADR-035 — AtlasFirstTokenSlow reads chat traffic and needs a minimum rate (PM, 2026-12-07, at CP-5)
**Status:** accepted.
**Context:** in the 5.4 drill (r3) the alert fired at 6 users. It read the model server's first-token histogram, which
also counts batch triage and agent steps, and its p95 rested on very few requests after a restart (cold prefix cache).
Over the same windows the gateway's own W1 (chat) p95 was 1.72–1.86 s, under the 2 s target; the one window above it
(2.95 s) held about 2 chats.
**Decision:** the alert reads `atlas_llm_ttft_seconds{workload="W1"}` (what S12 measures: chat users) and fires only
when p95 > 2 s for 5 min **and** chat first tokens run at >= 0.1/s (>= 30 in the 5-min window, about 8 active users;
the drill's 6 users ran at 0.08/s). Slowness on the model at large is still caught by AtlasQueueBacklog.
**Tests:** `deploy/observability/prometheus/alerts_test.yml`: slow with traffic fires; equally slow at 0.05/s stays
quiet; a slow batch on the model server with fast chat stays quiet. Live Prometheus reloaded with the new rule.

## ADR-036 — W2 runs fully local; only invalid output escalates (PM, 2026-12-07, at CP-6)
**Status:** accepted.
**Context:** ADR-032 sent local P1/P2 triage results to Claude. After the ADR-033 note, local priority on the test set
was 1.01 of Claude, and the hybrid route was 0.98: the escalation swapped good local answers for Claude's.
**Decision:** `router.w2_needs_cloud` escalates only invalid local output (`w2_invalid`). Outage failover (GB10 →
Claude Haiku → Gemini Flash-Lite, ADR-032 / G.3) is unchanged. This change was made after test results were seen; it
removes a rule rather than tuning one, and the readout's W2 decision (migrate) rests on local-only numbers.
**Effect (offline replay, $0; `hybrid-replay-adr036-2026-12-07.json`):** W2 escalation 38% → 0%. Hybrid W2 equals
local: priority 1.01, category 0.98, group 0.97, duplicates 0.99 of Claude. Hybrid cloud spend $339 → $338 a month.
**Tests:** `tests/test_router.py` (valid local triage stays local at P1, P2 and P4; invalid output still escalates
and fails over to Gemini).

## ADR-037 — Hardware: a 2-node pilot (PM, 2026-12-07, at CP-6)
**Status:** accepted. It changes ADR-031's 5-node recommendation into the scale-up step rather than the starting point.
**Context:** the measured cost model (step 6.1) put 5-node hybrid at $59–63K over 3 years, against $37K for staying
on Claude. 2-node hybrid is $31K. One GB10 meets first text in 2 s at the charter's peak (p95 1.0 s); full answers are
15–26 s (p50–p95), against the 8 s target.
**Decision:** pilot on **2 GB10-class nodes** (one serving, one spare for the 7–9-minute restart), behind a load
balancer, with W2 local (ADR-036), W1 and W3 hybrid, and W4 on Claude. Scale towards 5 nodes only if the pilot shows
the 8-second full-answer target is needed. **Pilot exit criteria** (READOUT §7): ≥ 70% local for W1 and W3, the
quality ratios in READOUT §2, and every hard gate at 0. **First check before buying:** Halcyon's real Claude invoice
and conversation lengths (the cost model's swing factor).
