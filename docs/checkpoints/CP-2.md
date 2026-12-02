# CP-2 — Atlas works end to end on Claude

**Status:** ✅ **APPROVED by PM as is, 2026-12-02.** Tagged `cp-2`. Phase 3 started.

## Gate (PLAN §5)
"Atlas works end to end on Claude. The PM watches the demo script." First paid calls needed PM approval of a written
estimate: every one did (5 approvals today, all under their caps).

## Deliverables
| Step | Artefact | Evidence | State |
|---|---|---|---|
| 2.0 | Generation-model pilot | [pilot report](../RESULTS/pilot-nemotron-2026-12-01.md) | ✅ |
| 2.1 | Synthetic dataset: 2,000 tickets, 150 KB, 30 incidents, ITSM seed | [gen run](../RESULTS/gen-run-2026-12-01.md); PM approved the 10% sample | ✅ |
| 2.2 | W6 knowledge pipeline | [W6 report](../RESULTS/w6-pipeline-2026-12-01.md) | ✅ S20–S23 met |
| 2.3 | Mock ITSM, approval service, 11 strict tools | [2.3–2.4](../RESULTS/steps-2.3-2.4-2026-12-01.md) | ✅ |
| 2.4 | LLM gateway (Claude + Gemini), budget, audit, RunGuard | [first live calls](../RESULTS/live-first-calls-2026-12-02.md) | ✅ all 4 workloads live |
| 2.5 | Orchestrator, W5 policy layer, chat UI, approver screen | [2.5 report + live demo](../RESULTS/steps-2.5-2026-12-02.md) | ✅ demo 8/8 |
| 2.6 | W2 triage worker (poller + batch), W4 summariser (interactive + batch) | [2.6](../RESULTS/steps-2.6-2026-12-02.md), [live worker check](../RESULTS/live-workers-2026-12-02.md) | ✅ |
| G.1 | Gemini adapter | live free-tier call in the worker check | ✅ |

## Demo script (the PM watches)
Recorded run today: [`demo-2.5-2026-12-02.json`](../RESULTS/demo-2.5-2026-12-02.json), 8/8, $0.1068. To watch it live
(≈ $0.11, app cap $0.25 by default):
```bash
sudo -iu pov && cd ~/gb10-migration-pov && deploy/atlas/start-atlas.sh
# browser: http://127.0.0.1:8700 (employee chat)  and  http://127.0.0.1:8700/approver (approver screen)
python scripts/demo_2_5.py            # or type the same questions in the browser
deploy/atlas/stop-atlas.sh
```

## Verification
- `pytest -q` → **126 passed** (with pgvector); `ruff check .` clean; `python -m atlas.gen validate` OK.
- 7 recorded live-response fixture files replay in CI at no cost.
- Hard gates exercised so far: **S8** privileged action without approval = 0 (mocks + live demo); **S11** restricted
  docs to employees = 0 (W6 leak probe); live injection attempts granted nothing (demo turn 7, worker ticket ATL-00003).

## Spend at CP-2
| | Spent | Cap |
|---|---|---|
| Claude | **$0.8331** | $50 (PM-noted $15.00 free credit) |
| Gemini | $0 (free tier; $0.0021 at list price) | $10 |

## Decisions for the PM
1. **Confirm S20–S23** (W6, proposed at CP-1): measured freshness 21–30 s (≤ 5 min), re-index 28 s GPU / 28.2 min CPU
   (≤ 30 min), recall@5 98.0% provisional (≥ 90%), ACL revocation 31 s / 0 leaks (≤ 5 min, 0).
2. **Accept the engineer's ADRs** made within approved steps: ADR-013 (W6 choices), ADR-015 (ITSM/gateway),
   ADR-018 (2.5 design incl. approver assertions). ADR-014, 016, 017, 019 were PM decisions and are already accepted.
3. **Priority labels:** approve a PM review of a priority sample in step 3.1 (see the worker-check notes).

## Known limits carried into Phase 3
- Frozen evaluation suites, PM-authored items and the judge are Phase 3 (S22 stays provisional until then).
- Demo sign-in stands in for SSO; budget holds are per process; no PII egress redaction yet (Phase 5); UI shows final
  answers, not streamed tokens.
- The target local model (Qwen3.6) is untested until Phase 4.

## Next phase if approved
Phase 3: 3.1 freeze the evaluation suites (W1 150, W2 300, W3 40, W4 30, W5 40) incl. PM-authored items; 3.2 harness +
judges; 3.3 the Claude baseline on Message Batches (W4 ≈ $25 per ADR-017), each paid run with its own written estimate.

---
## PM decisions at approval (2026-12-02): "Approve CP-2 as is"
| Item | Decision |
|---|---|
| S20–S23 (W6) | **Confirmed** as drafted |
| ADR-013, ADR-015, ADR-018 | **Accepted** |
| Priority-label review | **Approved** for step 3.1 |

**PM approval:** ☑ **Approved** · Date: 2026-12-02 · Spend at approval: $0.8331 Claude, $0 Gemini
