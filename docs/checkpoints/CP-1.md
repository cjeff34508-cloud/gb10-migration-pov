# CP-1 — Discovery and charter

**Status:** ✅ **APPROVED by PM, 2026-12-01.**

## Deliverables
| Step | Artefact | State |
|---|---|---|
| 1.1 | `docs/POV-CHARTER.md`: problem, scope, S1–S16, decision rule, load profile, budget | Draft ready |
| 1.2 | `docs/STAKEHOLDERS.md`: roles, the question each role needs answered, RACI | Draft ready |
| 1.3 | `docs/DECISIONS.md`: ADR-001 … ADR-008 | 3 Accepted, 5 Proposed |
| 1.4 | Repo skeleton + CI (ruff, pytest, gitleaks) + `atlas/config.py` (migration contract) | 13 tests pass, ruff clean |
| 1.5 | **Gemini added:** W2 two-vendor bake-off + failover (charter §2a, S17–S19, ADR-009, PLAN §6) | Draft ready |

## Verification
- `pytest -q` → 13 passed; `ruff check .` → clean. (Run as the PM: `cd /home/pov/gb10-migration-pov && pytest -q`.)
- Phase 1 committed. (Tags `cp-0`/`cp-1` were retired when the history was restarted for publication; these records are authoritative. Tagging resumes at `cp-2`.)
- No GPU used. No cloud API calls. $0 spent.

## PM decisions received 2026-11-30
- Gemini: free tier (ADR-009 accepted). Caps: hypothetical (ADR-007 accepted). Scope: **all 5 workloads**.
- **Claude cap $50** and **no paid tokens for testing** (ADR-010 accepted). Plan: ~$40 real Claude spend, baseline measurements only.

- **2026-12-01:** ADR-011 accepted (data generation on GB10 / Nemotron + Gemini + PM). Baseline via Message Batches (≈ $30). PM authorised the **Nemotron test + 10-minute pilot** ahead of CP-1 ($0, local).

- **2026-12-01 Nemotron test + pilot done ($0):** see [`RESULTS/pilot-nemotron-2026-12-01.md`](../RESULTS/pilot-nemotron-2026-12-01.md). 320 tok/s aggregate; schema-enforced output → 72% valid ticket batches, 100% valid KB; no memory risk (lowest 62 GiB free). Nemotron stopped afterwards; GPU idle.

## Decisions still needed from the PM
1. **Success-measure numbers** S1–S19 (charter §3): approve as drafted or change.
2. ~~Budget caps~~ → decided: Claude $50 (warning $40), Gemini $10 (free tier).
3. **ADR-002, 004, 005, 006, 007, 008, 009**: accept or change. ADR-009 includes **free tier vs paid** for Gemini.
4. **Scope:** keep all five workloads, or cut W4 / W2 to shorten the project?

## PM action (independent of approval)
✅ **Done 2026-11-30:** Gemini key created and stored; secrets made group-readable (ADR-003 addendum). Live test PASS for both Gemini models (ADR-009 verification). Spend: ~$0 (free tier, 2 tiny calls).

## Next phase if approved
Phase 2, step 2.1: generate the synthetic Halcyon dataset **on Nemotron (GB10) + Gemini free + PM, $0** (ADR-011), using the pilot's measured throughput. The PM reviews a 10% sample before the data is used.

## PM decisions at approval (2026-12-01)
| Item | Decision |
|---|---|
| S1–S19 | **Approved** as drafted |
| W6 knowledge pipeline | **Added** (ADR-012). S20–S23 drafted, confirmed at CP-2 |
| ADR-002 (weights linked, not copied) | **Accepted**: bind-mount or symlink |
| ADR-004 (compose) | **Accepted** |
| ADR-005 (Claude API rules) | **Accepted** |
| ADR-006 (one local model) | **Accepted** |
| ADR-008 (synthetic data) | **Accepted**; data-source part superseded by ADR-011 |
| Budget | Claude $50 hard / $40 warn, ≈ $30 planned; Gemini free tier, $10 cap |

---
**PM approval:** ☑ **Approved** · Date: 2026-12-01 · Spend at approval: $0 Claude, ~$0 Gemini

---
*Wording edited for publication on 2026-12-01 with PM approval; the decisions are unchanged.*
