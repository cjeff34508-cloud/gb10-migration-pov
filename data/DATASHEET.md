# Datasheet: Halcyon synthetic dataset

| | |
|---|---|
| **What** | Synthetic data for a fictional company, Halcyon Freight: IT knowledge base, helpdesk tickets, major-incident bundles, and a mock ITSM seed |
| **Purpose** | Evaluate an IT copilot ("Atlas") before and after migrating it from the Claude API to a Dell Pro Max GB10 |
| **Real data?** | **No.** Every person, number, site and incident is invented. Email domain `halcyon-freight.example` (reserved TLD); phones in the fictional `555-01xx` range; badge IDs random |
| **Spec** | [`atlas/world.py`](../atlas/world.py), rendered as [`docs/HALCYON-WORLD.md`](../docs/HALCYON-WORLD.md) |
| **Generator** | `python -m atlas.gen …` ([`atlas/gen/`](../atlas/gen/)), resumable, schema-enforced |
| **Licence** | Generated data: MIT (with the repo). Public stand-in corpus (W6, fetched by `scripts/fetch_public_corpus.sh`, not committed): Kubernetes Documentation © The Kubernetes Authors, CC BY 4.0 |

## Authors (ADR-011)
Every record carries an `author` field. Every evaluation score is reported per author group.

| Author | Share | Produces |
|---|---|---|
| `code` (no model) | n/a | ITSM seed (users, assets, groups, incidents); every gold label; incident alerts and logs |
| `nemotron-3.5-lightning` (GB10, local) | ~70% of prose | KB articles, 1,600 tickets, incident chat |
| `gemini-3.5-flash-lite` (free tier) | ~20% of prose | 400 tickets, including **all** prompt-injection tickets and part of the Spanish tickets |
| PM (human) | ~10% of eval items | Hand-written evaluation questions (Phase 3) |

The free-tier note (ADR-009) applies: free-tier Gemini prompts may be used by Google to improve its products. Acceptable **only** because nothing here is real.

## Files (`data/halcyon/`)
| File | Content |
|---|---|
| `itsm.json` | 604 employees, 60 IT staff (`it_staff`, ADR-013), 611 assets, 12 groups (4 privileged; `IT-Staff` and `Security-Team` gate restricted KB articles), 19 services, 30 incidents |
| `kb.jsonl` + `kb/*.md` | 150 articles (spec, facts, audience, text) |
| `tickets.jsonl` | 2,000 tickets: gold labels + subject/body |
| `incidents/INC-*.json` | 30 bundles: alerts, chat, logs (20–80K tokens) and gold timeline/cause/impact/resolution |

## Quality checks applied at generation
- **Tickets:** schema-enforced output; every slot answered once; language matches; no label leakage (P1–P4, team names); requested PII present (the seeded phone or badge).
- **KB:** header (title, audience, owner, review date); length by type; language; every required company fact present (fuzzy ≥ 0.85; for Spanish articles, the fact's numbers and names must survive translation).
- **Incidents:** message times ordered; every scripted timeline event has a chat message within ±2 minutes; bundle size in the 20–80K token band.
- **Dataset:** priority shares within ±2 points of target; Spanish 15–25%; injection tickets Gemini-only (`python -m atlas.gen validate`).
- **Human:** the PM reviewed a 10% stratified sample (200 tickets, 15 KB articles, 3 incidents) on 2026-12-01: **approved as is** ([review sheet](../docs/RESULTS/data-review-sample.md)).

## Known limitations
- The text is model-written, so style may be more uniform than real tickets. The per-author reporting surfaces this.
- Spanish KB facts are checked by numbers and names, not wording.
- Incident logs are template noise plus scripted signal; real logs are messier.
