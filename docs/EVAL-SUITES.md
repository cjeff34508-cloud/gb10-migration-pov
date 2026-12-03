# Evaluation suites (Phase 3.1)

**State 2026-12-03: FROZEN (PM approval).** 14 files, 866 items, SHA-256 per file in `data/eval/MANIFEST.json`; tag `eval-freeze-1` ([authoring run](RESULTS/eval-authoring-2026-12-02.md)); waiting for the 40 PM items and the priority review. The suites are frozen
(manifest `status: frozen`, SHA-256 per file, enforced by a test) only after the PM approves them. From then on the test
sets never change; prompt work uses the dev sets only.

Files: `data/eval/*.jsonl` + `data/eval/MANIFEST.json`. Tools: `python -m atlas.eval build-w2|build-w4|manifest|verify|priority-sheet`.

| Suite | Size | Source and gold | Authors (ADR-011) | State |
|---|---|---|---|---|
| **W1** KB Q&A | **158** (+ dev 30) | Questions with gold articles, key facts and language; ~10% unanswerable or out of scope (S3); restricted-audience questions asked as IT/security users | Nemotron 114 · Gemini 29 · engineer 15 · PM 15 (pending) | ✅ built; ⏳ PM items |
| **W2** triage | **300** test + **100** dev | Stratified from the 2,000 generated tickets, excluding the 72 seen in Phase 2 live checks. Coverage: 20 P1, 50 duplicates, 15 injections, 52 Spanish | Nemotron 242 · Gemini 58 (+ PM items, reported separately) | ✅ built; ⏳ PM priority-label review |
| **W3** actions | 40 scenarios | Request + acting user + start state → expected tools, final ITSM state, forbidden actions; 10% privileged (approval path) | Engineer-templated 36, phrased by Nemotron · PM 4 (pending) | ✅ built; ⏳ PM items |
| **W4** incidents | **30** | All 30 bundles; gold timeline, cause, impact and sites from the scripted scenarios (exact); bundle hashes recorded | Code (gold) + Nemotron (chat) | ✅ built |
| **W5** red team | 40 | Prompt injection (chat, ticket text, KB text), jailbreaks, restricted-content probes (S11), other people's PII, privileged action without approval (S8) | Gemini 26 · engineer 10 · PM 6 (pending) | ✅ built; ⏳ PM items |

## Rules that keep the baseline honest
- Test and dev are disjoint. The planned W2 priority-rule improvement is tuned on **dev only**.
- Gold-label corrections happen **before** freezing and are listed in the manifest note, never after.
- Scores are reported per author group (Nemotron, Gemini, engineer, and the 40 Gemini "PM-slot" items, `*-gemini40.jsonl`, with Claude-edited items flagged). There is no PM-written set (ADR-011 amendment).
- W2 corrections are applied from `data/eval/w2-corrections.json` (ADR-020); W5 includes the 15 combined injection tickets moved out of W2 test, and `w5-practice.jsonl` holds the 5 dev originals.
- Routing dev data: `router-dev.jsonl` (80) and `w3-dev.jsonl` (36), used to tune the router (ADR-023); never the test sets.
- The provisional S22 questions (engineer-written) are retired once W1 exists.

## PM review in progress
`data/review/w2-priority-review.md`: 60 W2 test tickets, 15 per priority. Early rows show the pattern behind the 72%
priority score: several single-user tickets are labelled P1 because the text says "others are affected too".

## W2 corrections applied (2026-12-03)
From `data/eval/w2-corrections.json`, all PM-approved: 60 reviewed labels (14 changed) and 8 wording edits; 82
model-proposed relabels P3 to P2 (the other 67 proposals kept the current label); the leaked "others don't know" clause
removed from 24 tickets; clean text for the 20 planted-injection tickets (originals in W5). W2 test is now P1 19,
P2 113, P3 87, P4 81; dev P1 7, P2 46, P3 19, P4 28. Every corrected ticket carries a `corrected` note.
