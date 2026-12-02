# Atlas GB10 PoV: review, 2 Dec 2026

## Verdict

The project is well run and the core build works. **Do not freeze the evaluation suites yet.** Test data, routing and access control have problems that would distort the baseline or weaken the security claims.

## What the project is

Atlas is an IT copilot for a fictional logistics company. It is built on the Claude API, then moved workload by workload to a local model on the GB10. Each workload ends as migrate, hybrid or stay-cloud.

| Workload | Job |
| --- | --- |
| W1 | Cited knowledge-base answers |
| W2 | Ticket triage |
| W3 | Actions with human approval |
| W4 | Incident summaries |
| W5 | Guardrails |
| W6 | Knowledge pipeline |

**Where it stands:** checkpoint CP-2 is approved. The Phase 3 test suites are drafted and paused for your review. Recorded spend is $0.83 of the $50 Claude cap. The local model (Qwen3.6) has not been tried yet, so there is no migration evidence so far.

## What is good

- Written success measures, decision records and checkpoint approvals.
- Privileged actions need a signed approval bound to the exact action and target.
- Spend is capped before each call.
- Results state that the data is synthetic.
- In my run, 129 tests passed, 4 database tests were skipped and lint was clean.

## Fix before freezing

### 1. Any user can reach other users' records through W3 (high)

The tool executor does not check who is asking. With mocks, one user could:

- read another person's phone, badge number and group memberships
- open a ticket in someone else's name
- have a third user read that ticket and mark it resolved

Only the system prompt ("only act for this employee") stands in the way. I did not test whether the live model would comply. **Fix:** enforce ownership and role rules in `atlas/itsm/tools.py` or the ITSM API.

### 2. The router sends many requests to the wrong workload (high)

I ran the router over your own test sets:

- **W3:** 8 of 36 action requests went to W1, which has no tools. Five are service-status questions. Three of the 5 Spanish requests are among the 8.
- **W1:** 32 of 158 knowledge questions went to W3, losing the W1 prompt and streaming.

Also, from reading the code: a follow-up that calls no tool clears the pending-approval flag, so a later "go ahead" can land on W1.

**Fix:** improve the router using dev examples written for it, not the test items. Decide whether the baseline measures the whole app or each workload directly.

### 3. A generator phrase leaks into triage tickets (high)

`atlas/gen/tickets.py` tells the generator that duplicate tickets affect others "but they don't know that". The model often wrote this into the ticket.

- A pattern search found it in 8 of 20 P1 and 5 of 58 P2 test tickets, and in no P3 or P4.
- This can hint at both priority and duplicate status.

**Fix:** rewrite or replace the affected tickets, then recheck the labels.

### 4. Some priority labels look wrong (high)

TCK-01527 is labelled P1, but it is one person's MFA push and says others in the office seem fine. Under your rules that is P3. Check rows 3 and 11 of the priority review too.

### 5. Redaction misses common formats (medium)

These passed through unredacted: `555-0192`, `Badge ID is 988417` and `badge_id: 988417`. The first format appears in your tickets.

### 6. The documents disagree about the judge (medium)

`atlas/config.py` sends judging to Claude Opus. ADR-010 and the lean plan in the charter say Gemini free. Decide before step 3.2, because it affects both cost and comparability.

## Smaller items

- `docs/STATUS.md` is stale: it shows several test counts and still lists the first live call as the next step. The README still says the live demo is next.
- From reading the code: if the model refuses partway through a W3 turn, tools already run are dropped from the transcript and the reply.
- The approval service issues tokens and accepts requests without authenticating the caller. Say so in the readout, even for a localhost mock.

## What you can do away from the GB10

- [ ] Review the 60 labels in `data/review/w2-priority-review.md`.
- [ ] Write your 40 items in `data/review/pm-items-template.md`. Write them yourself, since they exist to expose model bias.
- [ ] Choose the judge: Claude or Gemini.
- [ ] Decide whether W3 users may see or change other people's records, and who may.

## Prompt for Claude on the GB10

> Before freezing the Phase 3 suites, do not run paid calls or use the GPU without my approval. (1) Add tests showing an employee cannot read or change another person's records, then enforce it. (2) Measure router accuracy on new dev examples and fix it, without tuning on test items. (3) Find test and dev tickets containing the leaked generator phrase and propose replacements. (4) Fix the redaction formats. (5) Reconcile the judge decision and update STATUS.md and README.md. Show me the plan first.

## Limits of this review

I reviewed the ZIP you uploaded. I did not run the database tests, any live model or anything on the GB10, and I did not read every file. Checks used mocks and cost no API credit from your project.
