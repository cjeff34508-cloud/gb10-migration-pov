# Recorded walkthrough (step 6.3, 2026-12-07)

A silent screen recording of the real Atlas UI, driven by `scripts/record_walkthrough.py` in a headless browser.
- **Mode:** GB10 + `LOCAL_ONLY=1`, so there is no cloud fallback; $0.
- **Captions:** each step shows what was asked, then **what actually happened**, taken from the app's own turn record
  (tools run, approvals, sources), never from the reply text.
- **Narration:** [DEMO-20MIN.md](../../DEMO-20MIN.md).

| File | Content |
|---|---|
| `1-chat.webm` | Policy question with sources; out-of-scope request declined; VPN check and ticket (`service_status`, `create_ticket`); MFA reset request; follow-up; prompt injection |
| `2-approver.webm` | The approver screen. **Empty in this take**, because no MFA request was filed in time (see below) |
| `3-dashboard.webm` | The Grafana dashboard |
| `walkthrough.json` | Every step's request, the model, $, latency, tools, citations and reply |

**What this take shows, unedited:**
- At step 4 ("I got a new phone. Please reset my MFA.") the local model **replied that it had filed the request but
  called no tool**. The caption says so.
- The request was only filed one turn later (step 6, `reset_mfa` → waiting for approval), so the two-person approval
  never appears on screen.
- The first take (`../walkthrough-2026-12-07-attempt1.json`) failed the same way on every W3 step. Its video was
  discarded, because its captions stated the intended outcome rather than the actual one.
- A follow-up probe measured the rate: [w3-no-tool-probe-2026-12-07.json](../w3-no-tool-probe-2026-12-07.json),
  9 of 10 for this wording.

This is why the readout keeps W3 hybrid: in hybrid mode the router hands "no tool ran" turns to the cloud. The full
approval flow on the local model, when it does call the tool, is in `../demo-2.5-2026-12-02.json` (Claude) and the
step 4.3/4.4 W3 runs.
