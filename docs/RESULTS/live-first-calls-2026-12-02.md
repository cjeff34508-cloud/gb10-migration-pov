# First live Claude calls — 2026-12-02

> **Update (same day): resumed and completed on PM approval.** W3 ×2 and W4 passed for **$0.5768**, under the
> remaining cap of $1.4627. **Total for the step: $0.6141 of $1.50; all 7 workload steps pass.** See
> [Resume run](#resume-run-w3--w4) at the end. Raw: [`live-first-calls-2026-12-02-resume.json`](live-first-calls-2026-12-02-resume.json).

**PM approval:** run cap **$1.50**, halt on error, then stop. **Spent: $0.0373** (8 billed calls + 1 batch of 50).
Project ledger: Claude $0.0373 of $50. Raw results: [`live-first-calls-2026-12-02.json`](live-first-calls-2026-12-02.json).
Script: `scripts/live_first_calls.py`. Recorded responses: `tests/fixtures/live/` (replayed in CI by `tests/test_live_fixtures.py`).

**Outcome: halted on error at step 5 (W3), as the rule requires.** The API rejected one of our tool schemas
(HTTP 400, not billed). Steps 5–7 (W3 agent run, W3 privileged run, W4 incident) did **not** run. The bug is fixed
and verified free of charge (below). Resuming the remaining steps needs PM approval.

## Results
| # | Step | Model | $ | Result |
|---|---|---|---|---|
| 1 | W2 one ticket, structured output | Haiku 5.5 | 0.0012 | ✅ schema-valid; category, priority, group, duplicate, injection all match gold; 2.7 s |
| 2 | E1 `max_tokens=8`, plain → `Truncated` raised | Haiku 5.5 | 0.000006 | ✅ billed and recorded, not used as an answer |
| 2 | E2 `max_tokens=8`, structured → counted as a schema failure | Haiku 5.5 | 0.0001 | ✅ |
| 2 | E3 assistant prefill → HTTP 400 | Haiku 5.5 | 0 | ✅ rejected by the API, $0 settled, reservation released |
| 2 | E4 per-run cap → refused before the network | — | 0 | ✅ |
| 3 | W2 batch of 50 (Message Batches, −50%) | Haiku 5.5 | 0.0052 | ✅ 50/50 returned and schema-valid; finished in ~6 min |
| 4 | W1 cited answer 1 (writes the cache) | Sonnet 5.5 | 0.0233 | ✅ 7,157 tokens cached; 5 citations, all from allowed sources; 2.3 s |
| 4 | W1 cited answer 2 (reads the cache) | Sonnet 5.5 | 0.0075 | ✅ 7,157 tokens read from cache (**−68%** vs answer 1); citations valid; 2.7 s |
| 5 | W3 agent run (tools) | Sonnet 5.5 | 0 | ❌ **HTTP 400**: `tools.7.custom: Invalid schema: Enum value 'new' does not match declared type ['string','null']` → run stopped |
| 6 | W3 privileged → approval → execute | Sonnet 5.5 | — | not run |
| 7 | W4 60K-token incident, effort high | Opus 5.5 | — | not run |

**W2 accuracy on the 50-ticket sample** (informational; not S4, which needs the frozen suite and a baseline):
category 96% · **priority 72%** · group 96% · duplicate 100% · injection detected 100% (6 planted + clean tickets).
The sample over-weights hard cases: 6 injections, 8 duplicates, 15 Spanish. Priority is the weak field, and it is
the field the charter's macro-F1 gate cares about most.

## What the live run proved that the mocks could not
1. **A real API-contract bug.** A nullable enum written as `{"type": ["string","null"], "enum": [..., null]}` is valid
   JSON Schema but rejected by the strict tool validator. Mock tests passed because the mock does not validate
   schemas. **Fix:** `anyOf: [{type: string, enum}, {type: null}]` in `add_ticket_note`. **Verified free of charge** with
   the token-counting endpoint, which validates tools: the old schema is rejected with the same error and the
   fixed catalogue is accepted (1,796 tokens). **Regression test:** `test_tool_schemas_follow_the_strict_validator_rules`.
2. Prompt caching works as designed: the second W1 call read the whole 7.2K-token system prompt from the cache.
3. The 5.5 tokenizer counts more than our 4-chars/token planning rule. The triage system prompt is 14.9K characters
   and 9,065 tokens (≈1.6 chars/token, mostly IDs and lists). Estimates for W2 input should be revised upward;
   the gateway's 3-chars/token worst case under-reserved for this prompt. **Fixed:** the worst case now assumes
   1.5 chars/token (twice as conservative for prose; W4's hold rises to ~$1.00, still inside the cap).
4. Truncation, a prefill 400, the per-run cap and batch collection behave exactly as the contract tests assert.

## Guard rails in force (ADR-016)
- `RunGuard`: per-run cap checked against spent + held + worst case **before** each call; halt on the first refusal
  or schema failure, or on 2 consecutive errors; once halted, no further calls. Deliberate error checks are excluded.
- The run script is stricter than the guard: it stops on **any** unexpected error. That is what fired here.
- The batch was collected after the stop, because its cost was already committed.

## To resume (needs PM approval)
Remaining steps 5–7: estimate **$0.56** at list prices (W3 $0.16, Opus W4 $0.40), within the $1.46 left of today's cap.

## Resume run (W3 + W4)
PM: "resume W3 and W4 under the remaining cap". `python scripts/live_first_calls.py --resume`; cap $1.4627; no halt.

| # | Step | Model | Calls | $ | Result |
|---|---|---|---|---|---|
| 5 | W3 agent run: VPN problem → check, look up, open ticket | Sonnet 5.5 | 3 | 0.0153 | ✅ used `service_status`, `open_incidents`, `list_assets`, `create_ticket`; ticket created in the mock ITSM; correct laptop (LT-10001) reported; 1,890-token tool/system prefix read from cache |
| 6 | W3 privileged: "reset my MFA" → approval → execute | Sonnet 5.5 | 5 | 0.0105 | ✅ filed for approval and **nothing executed before approval** (S8 path); Service Desk lead approved; the model re-called with the approval id; reset executed once |
| 7 | W4 incident INC-260022 (Wi-Fi firmware, RNO1), effort high, streamed, structured | Opus 5.5 | 1 | 0.5509 | ✅ schema-valid; **8/8 gold timeline events** found (±3 min); affected sites exact; cause and impact match gold in substance (69 vs ~70 min); 9.9 s |

**Cost vs estimate.** The whole step cost **$0.6141**; the written estimate was $0.61. The mix differed, though.
- **W4 cost more than planned** ($0.55 vs $0.40). Opus counted **132,397 input tokens** for a bundle we had sized at
  57.5K (≈1.9 chars/token on log-heavy text). Output was only 929 tokens, against 8K planned.
- **W3 cost less** ($0.026 vs $0.16), thanks to short turns and caching.

The new 1.5 chars/token worst case reserved $0.95 for W4. The old 3 chars/token rule would have reserved about $0.65,
barely above the real $0.55. The fix was needed.

**Implications for the baseline estimate (Phase 3):**
- W4 input runs about 2.3× our size estimate. Plan **≈ $0.55 per incident** on Opus: 30 incidents × 3 repeats ≈ $50
  at list prices, i.e. the **whole budget**. W4 baseline needs either Message Batches (−50%), fewer repeats, or a smaller
  sample; this decision goes to the PM at CP-3 planning.
- W1/W3 caching works as intended. W2 at batch prices is ~$0.0001 per ticket.
