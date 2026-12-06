"""Atlas as an MCP client (option A): runs W3 tool calls through an MCP session instead of calling `Executor` directly.

`McpExecutor` has the same `run(name, args) -> ToolResult` interface as `Executor`, so the orchestrator's tool loop
is unchanged. The orchestrator is synchronous and the MCP SDK is async, so each executor owns a small event loop on
a background thread that holds one client session open.

Transports:
- `in_memory(itsm, approvals, actor)`: the server runs in-process (used by the evaluation harness and tests). The
  calls still cross the full MCP protocol: JSON-RPC messages, the tool list, and input validation against each
  tool's schema.
- `stdio(actor)`: launches `python -m atlas.itsm.mcp_server` as a subprocess, as a desktop or IDE client would.
"""

from __future__ import annotations

import asyncio
import sys
import threading
from contextlib import asynccontextmanager

from atlas.itsm.tools import ToolResult

TIMEOUT_S = 60


class McpExecutor:
    def __init__(self, connect):
        """`connect()` is an async context manager that yields an initialised `mcp.ClientSession`."""
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._loop.run_forever, daemon=True, name="atlas-mcp")
        self._thread.start()
        self._ready = threading.Event()
        self._error: BaseException | None = None
        self.session = None
        self._closed: asyncio.Event | None = None
        self._main = asyncio.run_coroutine_threadsafe(self._hold(connect), self._loop)
        if not self._ready.wait(TIMEOUT_S):
            raise TimeoutError("MCP session did not start")
        if self._error:
            raise self._error

    async def _hold(self, connect) -> None:
        self._closed = asyncio.Event()
        try:
            async with connect() as session:
                self.session = session
                self.tools = (await session.list_tools()).tools
                self._ready.set()
                await self._closed.wait()
        except BaseException as e:  # noqa: BLE001 - surfaced to the caller of __init__
            self._error = e
            self._ready.set()

    def run(self, name: str, args: dict) -> ToolResult:
        fut = asyncio.run_coroutine_threadsafe(self.session.call_tool(name, args), self._loop)
        res = fut.result(TIMEOUT_S)
        text = "".join(getattr(c, "text", "") for c in res.content)
        pending = (res.structuredContent or {}).get("pending_approval")
        return ToolResult(text, is_error=bool(res.isError), pending_approval=pending)

    def close(self) -> None:
        if self._closed is not None:
            self._loop.call_soon_threadsafe(self._closed.set)
        try:
            self._main.result(TIMEOUT_S)
        finally:
            self._loop.call_soon_threadsafe(self._loop.stop)
            self._thread.join(TIMEOUT_S)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def in_memory(itsm, approvals, actor: str) -> McpExecutor:
    from mcp.shared.memory import create_connected_server_and_client_session

    from atlas.itsm import mcp_server

    def connect():
        return create_connected_server_and_client_session(mcp_server.build(itsm, approvals, actor))

    return McpExecutor(connect)


def stdio(actor: str, itsm_url: str = "http://127.0.0.1:8704", approvals_url: str = "http://127.0.0.1:8705"):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "atlas.itsm.mcp_server", "--actor", actor, "--itsm", itsm_url, "--approvals", approvals_url],
    )

    @asynccontextmanager
    async def connect():
        async with stdio_client(params) as (r, w), ClientSession(r, w) as session:
            await session.initialize()
            yield session

    return McpExecutor(connect)
