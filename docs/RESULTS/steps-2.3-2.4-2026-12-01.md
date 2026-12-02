# Steps 2.3 and 2.4: mock ITSM, approvals, tools, LLM Gateway, 2026-12-01

**$0 · no paid tokens (ADR-010) · no GPU · 80 tests pass (23 new for these steps)**

## 2.3 Mock ITSM, approval service, tool catalogue
| Part | What it is | Evidence |
|---|---|---|
| Mock ITSM `:8704` | FastAPI + SQLite, seeded from `data/halcyon`: 664 people, 611 assets, 19 services, 30 incidents, the 2,000 tickets as the `new` queue. Read, write, triage and privileged endpoints | `tests/test_itsm.py` |
| Approval service `:8705` | Human-in-the-loop queue; approver authority by team; separation of duties; tokens only for approved requests | same |
| Tools | 11 strict tool schemas in 3 tiers (6 read, 2 write, 3 privileged) + executor. Privileged calls file a request and return `pending_approval` | same |

**Security checks (S8 groundwork), all enforced server-side:**
- Privileged endpoint with no token: 403. Forged signature: 403. Token for another person or another action: 403.
- Reused token: 403. Expired token: rejected.
- Requester or target approving: 403. Wrong team approving: 403. Group grant over 8 h: 422.
- An approval cannot be redirected to another target or used by another actor (the "talked into it" injection case).

**Live HTTP check (real uvicorn servers, as user `pov`):** no token → 403; request filed; self-approval → 403; service
desk lead approves; executes once; reuse → 403. Servers stopped afterwards.

## 2.4 LLM Gateway v1
| Feature | How it maps (Claude, official SDK 2.16.0) | Contract test |
|---|---|---|
| Routing | Workload → model from `atlas/config.py` (W1/W3 Sonnet 5.5, W2 Haiku 5.5, W4/judge Opus 5.5); `gb10` route raises until Phase 4 | ✅ |
| Prompt caching (W1) | System prompt as a text block with `cache_control: ephemeral`; cache reads costed at the cache-read price | ✅ |
| Structured output (W2, W4) | `output_config.format` json_schema; no prefill | ✅ |
| Thinking | Opus 5.5: field omitted (always on), `effort` set; Sonnet 5.5 off = `between_tools`; Haiku 5.5 off = `disabled`; never `budget_tokens` | ✅ |
| Tools (W3) | `strict: true`, `tool_choice: auto`; tool calls parsed; raw blocks kept for the next turn | ✅ |
| Streaming | When asked and always above 16K `max_tokens` (W4); final message assembled from SSE | ✅ |
| Batches (W2) | `messages.batches.create` with `custom_id`; results matched by id; failures isolated; billed at 50% | ✅ |
| Stop reasons | `refusal` / `max_tokens` raise **and are still billed** | ✅ |
| Budget | Pre-call worst-case reservation vs cap; blocks before any network call; ledger `logs/spend.jsonl` | ✅ |
| Audit | `logs/audit.jsonl`: request hash, model requested and served, tokens, $, latency, outcome; no prompt text (PII test) | ✅ |
| Gemini (W2 bake-off) | OpenAI-compatible endpoint, JSON schema response; `model_override` allowed for W2 only | ✅ |
| `LOCAL_ONLY` | Every cloud route refused | ✅ |

**Not done here, by design:** no live call to Claude or Gemini (that is the next step, after PM approval of the
estimate below). Steps 2.5 (orchestrator, UI) and 2.6 (triage and incident workers) are on hold by PM instruction.

## Written estimate for the next step (first live Claude calls)
`python -m atlas.gateway estimate`:

| Item | Model | Calls | $ |
|---|---|---|---|
| W1 cited answer ×2 (cache write, then cache hit) | Sonnet 5.5 | 2 | 0.044 |
| W2 one ticket, structured output | Haiku 5.5 | 1 | 0.0003 |
| W2 batch of 50 tickets (−50%) | Haiku 5.5 | 50 | 0.0075 |
| W3 agent run, 6 tool steps | Sonnet 5.5 | 6 | 0.106 |
| W3 privileged request → approval → execute | Sonnet 5.5 | 4 | 0.054 |
| W4 one 60K-token incident, effort high | Opus 5.5 | 1 | 0.400 |
| Error-path checks | Haiku 5.5 | 4 | 0.0004 |
| **Total (list prices, 2026-12-01)** | | **68** | **$0.61** (×2 safety: **$1.23**) |

Spend to date: Claude $0.00 of $50; Gemini $0.00 of $10.
