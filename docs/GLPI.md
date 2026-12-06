# GLPI: a real ITSM behind Atlas (option B)

Option B (PM, 2026-12-06; ADR-029) puts **GLPI 11.0.14** on the box in place of the mock ITSM for demos. GLPI is a
GPL open-source IT service-management suite: service desk, asset inventory, users and groups. It runs as two CPU
containers (GLPI and MariaDB), so it does not compete with the model for the GPU. Atlas reaches it through the same
tool layer and MCP server as before (ADR-028).

**Scoring is unchanged.** The frozen evaluation still runs on the mock ITSM, so the comparison with the Claude
baseline holds.

## What lives where

| Data | System | Why |
|---|---|---|
| People (664), sites (38), IT teams (7), managers | **GLPI** | Users, locations, groups and supervisors |
| Assets: 238 laptops, 292 scanners, 81 label printers | **GLPI** | Computers, peripherals and printers, each with an owner and a site |
| Tickets (2,000 seeded, plus whatever Atlas opens), categories, priorities, assigned team, follow-up notes | **GLPI** | Tickets, the ITIL category tree and follow-ups. Atlas-made tickets are numbered `GLPI-<id>` |
| Service status, major incidents | Mock ITSM | GLPI has no live service-status feed |
| MFA reset, account unlock, group grant (privileged) | Mock ITSM + approval service | GLPI has no identity actions. The approval-token check stays where it was built and tested |
| MFA and lock flags, access groups | Mock ITSM | These belong to the identity system, not the ITSM |

`atlas/itsm/glpi.py` (`GlpiItsm`) presents the mock ITSM's HTTP surface (same paths, same JSON) and routes each call
to GLPI or the mock. As a result, `Executor`'s ownership rules (ADR-022), the approval flow and the MCP server work
unchanged.

## Set up and run (all on 127.0.0.1)

```bash
deploy/glpi/setup.sh                # first time: passwords, containers, secure defaults, API, service account
python scripts/glpi_seed.py         # load the Halcyon world (about 1 minute; idempotent)
# Atlas demo on the GB10 model, tools over MCP, tickets in GLPI ($0):
ATLAS_PROVIDER=gb10 ATLAS_LOCAL_ONLY=1 ATLAS_TOOLS=mcp ATLAS_ITSM=glpi deploy/atlas/start-atlas.sh
python scripts/demo_glpi.py         # 4 scripted turns, checked against GLPI's own API
# MCP server for a desktop/IDE agent, backed by GLPI:
python -m atlas.itsm.mcp_server --actor U00001 --backend glpi
```

**URLs:**
- GLPI UI: http://127.0.0.1:8720. The admin user is `glpi`; its password is `GLPI_ADMIN_PASSWORD` in
  `~/.config/pov/glpi.env`.
- Atlas: http://127.0.0.1:8700.

**Stop:** `deploy/atlas/stop-atlas.sh`, then `docker compose --env-file ~/.config/pov/glpi.env -f deploy/glpi/compose.yaml stop`.

**Security set-up** (`setup.sh`):
- The default admin password is replaced.
- The default `tech`, `normal` and `post-only` accounts are disabled.
- Atlas uses its own `atlas-svc` account: the Technician profile, plus read access to sites and categories.
- The API client admits only the Docker bridge range, and the port is published on 127.0.0.1 only.
- All passwords are generated, stored mode 600 and never printed.

## Evidence (2026-12-06, $0)

- **Executor checks against GLPI:**
  - An employee reads their own record (real site) and assets.
  - An employee is refused another person's ticket.
  - Service Desk staff read anyone's ticket, with category, subcategory, priority and site from GLPI.
  - Tickets and follow-up notes are created in GLPI.
- **Live demo** (`scripts/demo_glpi.py`, two runs) with Atlas on the GB10 model, tools over MCP and GLPI. Both runs **passed 3/3 checks**:
  - The laptop answer came from GLPI.
  - Exactly one new GLPI ticket was opened, with the signed-in user as requester.
  - The MFA reset was filed for approval and not executed.
- **The first demo run found a defect**: the local model wrote a null tool argument as the text `"None"`.
  - The MFA request was never filed, but the model said it was.
  - Fixed in the GB10 adapter (ADR-030); see below.
- **Not fixed (postmortem):**
  - In the demo, the W1 question ("set up the VPN on a new laptop") is still answered with a refusal, which is the over-refusal pattern from 4.3/4.4.
  - When a tool call fails, the model can still claim it succeeded. Atlas does not yet check that a "done" or "filed" claim matches a successful tool result.
