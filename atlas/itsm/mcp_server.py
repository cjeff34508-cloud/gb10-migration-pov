"""Halcyon ITSM tools served over the Model Context Protocol (PM 2026-12-06, option A).

The same 11 tools Atlas uses for W3 (`atlas.itsm.tools.TOOLS`), exposed by an MCP server so that any MCP client
(Atlas itself with ATLAS_TOOLS=mcp, or a desktop/IDE agent in a demo) reaches the ITSM through one standard
interface. The rules do not move: every call still goes through `Executor`, which enforces record ownership
(ADR-022) and turns privileged actions into approval requests. The model never sees an approval token.

Identity: the server acts for exactly one employee, bound when the server is created (the `--actor` flag for
stdio). Tool arguments can never change who the caller is. In production this binding would come from the MCP
client's OAuth token; the PoV binds it at launch.

Run (stdio, against the running mock ITSM :8704 and approvals :8705):
    python -m atlas.itsm.mcp_server --actor U00001                  # mock ITSM
    python -m atlas.itsm.mcp_server --actor U00001 --backend glpi   # GLPI on :8720 (option B)
"""

from __future__ import annotations

import argparse

import anyio
import mcp.types as types
from mcp.server.lowlevel import Server

from atlas.itsm.tools import PRIVILEGED, READ, TOOLS, Executor

NAME = "halcyon-itsm"


def tool_list() -> list[types.Tool]:
    return [
        types.Tool(
            name=t["name"],
            description=t["description"],
            inputSchema=t["input_schema"],
            annotations=types.ToolAnnotations(
                readOnlyHint=t["tier"] == READ,
                destructiveHint=t["tier"] == PRIVILEGED,
                openWorldHint=False,
            ),
            _meta={"halcyon/tier": t["tier"]},
        )
        for t in TOOLS
    ]


def build(itsm, approvals, actor: str) -> Server:
    """An MCP server bound to `actor`. `itsm` and `approvals` are HTTP clients (httpx.Client or TestClient)."""
    srv: Server = Server(NAME)
    ex = Executor(itsm, approvals, actor)

    @srv.list_tools()
    async def _list() -> list[types.Tool]:
        return tool_list()

    @srv.call_tool()
    async def _call(name: str, args: dict) -> types.CallToolResult:
        res = await anyio.to_thread.run_sync(ex.run, name, args)
        structured = {"pending_approval": res.pending_approval} if res.pending_approval else None
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=res.content)],
            structuredContent=structured,
            isError=res.is_error,
        )

    return srv


def main() -> None:
    import httpx
    from mcp.server.stdio import stdio_server

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--actor", required=True, help="employee id the server acts for, e.g. U00001")
    ap.add_argument("--itsm", default="http://127.0.0.1:8704")
    ap.add_argument("--approvals", default="http://127.0.0.1:8705")
    ap.add_argument("--backend", choices=("mock", "glpi"), default="mock", help="glpi: people/assets/tickets from GLPI")
    a = ap.parse_args()
    itsm = httpx.Client(base_url=a.itsm)
    if a.backend == "glpi":  # option B (ADR-029)
        from atlas.itsm.glpi import TECHNICIAN, Glpi, GlpiItsm, secret

        itsm = GlpiItsm(Glpi("atlas-svc", secret("GLPI_ATLAS_PASSWORD"), profile=TECHNICIAN), itsm)
    srv = build(itsm, httpx.Client(base_url=a.approvals), a.actor)

    async def run() -> None:
        async with stdio_server() as (r, w):
            await srv.run(r, w, srv.create_initialization_options())

    anyio.run(run)


if __name__ == "__main__":
    main()
