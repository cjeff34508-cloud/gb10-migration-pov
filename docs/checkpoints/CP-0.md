# CP-0 — Environment

**Status:** ✅ APPROVED by PM, 2026-11-30

## Deliverables
| Step | Result |
|---|---|
| 0.1 Service user `pov`, groups `pov, sudo, docker`, linger, home `pov:pov 2770` | Done |
| 0.2 `one-model-guard`, `mem-guard` installed in `/usr/local/bin` | Done |
| 0.3 Plan saved in the workspace | Done |
| 0.4 Git identity and HTTPS credential helper reading `~/.config/pov/GIT_TOKEN` | Done |
| 0.5 Keys (Anthropic, Hugging Face, NGC, GitHub) in `~/.config/pov/` + `secrets.env` | Done by PM; contents **not** read by the engineer |
| 0.6 Decision: keep `pov` in sudo | Accepted, ADR-003 |

## Verification evidence (engineer, read-only, 2026-11-30)
User, groups, linger and home permissions; guards installed and refusing an impossible memory request; workspace writable;
git identity and credential helper; GPU visible and free; PoV ports free. All PASS.

## Deferred
The key check (lengths + API status codes) was not run at CP-0. The Gemini key was verified live on 2026-11-30 (ADR-009);
the GitHub credential at the first push; the Anthropic key is first exercised by the baseline (CP-3).

## PM decisions recorded
- Keep `pov` in sudo (ADR-003). The GPU is not needed in Phase 1.
- Gemini deferred until needed (later added on W2, ADR-009).
- The PoV is a **standalone** repository (ADR-001).

---
*Wording edited for publication on 2026-12-01 with PM approval; the decisions are unchanged.*
