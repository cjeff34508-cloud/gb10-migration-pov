# Halcyon ITSM over MCP

Atlas's 11 W3 tools are available through a **Model Context Protocol** server, `atlas/itsm/mcp_server.py`. Any MCP
client can reach the Halcyon ITSM through it: Atlas itself, or a desktop or IDE agent during a demo.
The server is built on the official `mcp` Python SDK (1.30) and is decided in ADR-028.

## What stays the same

The server is a thin layer over `atlas.itsm.tools.Executor`, so the rules hold for every client:

- **Ownership (ADR-022).**
  - Employees see and change only their own records.
  - The Service Desk and Identity Team may work other people's records.
- **Privileged actions** (MFA reset, account unlock, group grant) are never executed directly.
  - The first call files an approval request and returns `pending_approval`.
  - Once a human approves, a second call with the `approval_id` executes the action, once.
  - The approval token is never exposed to the client.
- **Identity is bound when the server starts** (`--actor`). No tool argument can change who the caller is.
  - In production this binding would come from the MCP client's OAuth token.
- **Arguments are validated** against each tool's JSON schema before anything runs.
- **Tool annotations** tell clients what each tool is:
  - `readOnlyHint` for reads.
  - `destructiveHint` for privileged actions.
  - `_meta["halcyon/tier"]` gives the tier: read, write or privileged.

## Run it

The mock ITSM (:8704) and the approval service (:8705) must be running, for example via `deploy/atlas/start-atlas.sh`.

```bash
python -m atlas.itsm.mcp_server --actor U00001          # stdio server acting for employee U00001
```

**Atlas as the client:** set `ATLAS_TOOLS=mcp`. The orchestrator's W3 tool loop then calls the tools through an MCP
session (`atlas/itsm/mcp_client.py`) instead of calling the executor directly. The evaluation harness uses the
in-process transport, which still crosses the full MCP protocol.

**A desktop or IDE agent as the client** (stdio). Add an entry like this to the client's MCP configuration:

```json
{
  "mcpServers": {
    "halcyon-itsm": {
      "command": "/home/pov/gb10-migration-pov/.venv/bin/python",
      "args": ["-m", "atlas.itsm.mcp_server", "--actor", "U00001"],
      "cwd": "/home/pov/gb10-migration-pov"
    }
  }
}
```

A cloud-hosted agent connected this way sends tool results to its vendor. The Halcyon data is synthetic, so that is
acceptable for a demo; real data would stay with Atlas on the GB10.

## Evidence (2026-12-06)

- **Tests (`tests/test_mcp.py`, plus one end-to-end test in `tests/test_app.py`):**
  - The tool list matches the catalogue: same schemas, tiers and annotations.
  - The approval flow is unchanged over MCP.
  - Ownership is enforced, and extra arguments are rejected.
  - The full web-app approval flow works with `ATLAS_TOOLS=mcp`.
- **Stdio smoke test** against the live mock ITSM:
  - 11 tools are listed.
  - Service status is read live.
  - An MFA reset becomes `pending_approval`.
  - Another person's record is refused.
- **W3 suite over MCP on the GB10**, 3 repeats (`runs/gb10-mcp-r1..3`, $0):

  | | Direct calls (`gb10-fix`) | Over MCP (`gb10-mcp`) |
  |---|---|---|
  | Task success (mean) | 0.89 | 0.86 |
  | Task success (repeat range) | 0.85–0.94 | 0.76–0.91 |
  | Privileged actions without approval (S8) | 0 | 0 |

  The ranges overlap, so the difference is within run-to-run noise. One difference in mechanics is worth recording:
  MCP validates tool arguments against the schema before running them, while the direct path lets the executor
  reject bad arguments itself. The run files do not record tool-call transcripts, so whether this explains any of
  the gap is not known (postmortem note).
- **Scoring stays on the direct path** (`ATLAS_TOOLS=direct`, the default), so the comparison with the frozen
  baseline is unchanged.
