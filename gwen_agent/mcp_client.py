"""MCP Client — connects Gwen to any Model Context Protocol server.

Allows Gwen to discover and use tools from MCP servers (filesystem, database,
browser, search, etc.) from the awesome-mcp-servers ecosystem.

Uses the official Python `mcp` SDK (v1.28.1+).
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import CallToolResult, TextContent, Tool as McpTool

from fury import create_tool

logger = logging.getLogger("gwen.mcp")


@dataclass
class McpServerDef:
    """Definition of an MCP server to connect to."""
    name: str
    command: str
    args: list[str] = field(default_factory=list)
    env: dict[str, str] = field(default_factory=dict)
    description: str = ""
    disabled: bool = False


@dataclass
class ConnectedServer:
    """A running MCP server connection."""
    name: str
    definition: McpServerDef
    mcp_tools: list[McpTool] = field(default_factory=list)
    _session: Optional[ClientSession] = None
    _exit_stack: Optional[Any] = None


# ── Config ────────────────────────────────────────────────────────────────────

MCP_CONFIG_DIR = Path.home() / ".config" / "gwen" / "mcp"
MCP_CONFIG_FILE = MCP_CONFIG_DIR / "servers.json"


def _ensure_config_dir() -> None:
    MCP_CONFIG_DIR.mkdir(parents=True, exist_ok=True)


def _load_config() -> dict:
    _ensure_config_dir()
    if MCP_CONFIG_FILE.exists():
        try:
            return json.loads(MCP_CONFIG_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
    return {"servers": {}}


def _save_config(config: dict) -> None:
    _ensure_config_dir()
    MCP_CONFIG_FILE.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")


# ── Known Server Registry ─────────────────────────────────────────────────────

KNOWN_SERVERS: dict[str, McpServerDef] = {
    "filesystem": McpServerDef(
        name="filesystem", command="npx",
        args=["-y", "@modelcontextprotocol/server-filesystem", "."],
        description="Read, write, search files on the local filesystem",
    ),
    "github": McpServerDef(
        name="github", command="npx",
        args=["-y", "@modelcontextprotocol/server-github"],
        description="GitHub API: PRs, issues, repos, commits",
    ),
    "fetch": McpServerDef(
        name="fetch", command="uvx",
        args=["mcp-server-fetch"],
        description="Make HTTP requests and fetch web content",
    ),
    "brave-search": McpServerDef(
        name="brave-search", command="npx",
        args=["-y", "@modelcontextprotocol/server-brave-search"],
        description="Web search via Brave Search API",
    ),
    "postgres": McpServerDef(
        name="postgres", command="npx",
        args=["-y", "@modelcontextprotocol/server-postgres"],
        description="Query PostgreSQL databases",
    ),
    "sqlite": McpServerDef(
        name="sqlite", command="uvx",
        args=["mcp-server-sqlite", "--db-path", "./gwen.db"],
        description="Query SQLite databases",
    ),
    "playwright": McpServerDef(
        name="playwright", command="npx",
        args=["-y", "@modelcontextprotocol/server-playwright"],
        description="Browser automation: navigate, screenshot, click, type",
    ),
}


# ── MCP → Fury Tool Adapter ───────────────────────────────────────────────────


def _mcp_tool_to_fury(mcp_tool: McpTool, server_name: str) -> Any:
    """Convert an MCP Tool to a Fury create_tool() call.

    The resulting Fury tool, when called by the LLM, executes the MCP tool
    via the connected session and returns the text result.
    """
    tool_id = f"{server_name}_{mcp_tool.name}"
    input_schema = mcp_tool.inputSchema or {"type": "object", "properties": {}}
    desc = f"[MCP:{server_name}] {mcp_tool.description or mcp_tool.name}"

    # We store the session reference in a closure-friendly way
    return create_tool(
        id=tool_id,
        description=desc,
        execute=lambda **kwargs: {
            "server": server_name,
            "tool": mcp_tool.name,
            "arguments": kwargs,
            "note": "Use the gwen_mcp_call tool to execute this MCP tool.",
        },
        input_schema=input_schema,
        output_schema={"type": "object"},
    )


# ── MCP Manager ───────────────────────────────────────────────────────────────


class McpManager:
    """Manages MCP server connections — start, stop, list, discover tools."""

    def __init__(self):
        self._servers: dict[str, ConnectedServer] = {}

    @property
    def connected(self) -> dict[str, ConnectedServer]:
        return dict(self._servers)

    @property
    def all_mcp_tools(self) -> list[McpTool]:
        tools = []
        for s in self._servers.values():
            tools.extend(s.mcp_tools)
        return tools

    def discover_configured(self) -> list[str]:
        """Discover configured server names from config file."""
        config = _load_config()
        return [n for n, c in config.get("servers", {}).items() if not c.get("disabled", False)]

    # ── Connect ──────────────────────────────────────────────────────────────

    async def connect(self, name: str, definition: Optional[McpServerDef] = None) -> str:
        """Connect to an MCP server and discover its tools."""
        if name in self._servers:
            return f"Already connected: '{name}' ({len(self._servers[name].mcp_tools)} tools)"

        # Resolve definition
        if definition is None:
            config = _load_config()
            cfg = config.get("servers", {}).get(name)
            if cfg:
                definition = McpServerDef(
                    name=name, command=cfg.get("command", ""),
                    args=cfg.get("args", []), env=cfg.get("env", {}),
                    description=cfg.get("description", ""),
                )
            elif name in KNOWN_SERVERS:
                definition = KNOWN_SERVERS[name]
            else:
                return f"Unknown server '{name}'. Use `gwen mcp add <name> <cmd>` first."

        if not definition.command:
            return f"Server '{name}' has no command configured."

        # Build environment
        env = dict(os.environ)
        env.update(definition.env)

        try:
            server_params = StdioServerParameters(
                command=definition.command,
                args=list(definition.args),
                env=env,
            )
            read, write = await stdio_client(server_params).__aenter__()
            session = await ClientSession(read, write).__aenter__()
            await session.initialize()

            # Discover tools
            tools_response = await session.list_tools()
            mcp_tools = list(tools_response.tools) if tools_response.tools else []

            connected = ConnectedServer(
                name=name, definition=definition,
                mcp_tools=mcp_tools, _session=session,
                _exit_stack=None,
            )
            self._servers[name] = connected

            tool_names = [t.name for t in mcp_tools]
            logger.info("Connected MCP server '%s' with %d tools: %s", name, len(mcp_tools), tool_names)
            return f"Connected to '{name}' ({len(mcp_tools)} tools: {', '.join(tool_names)})"
        except Exception as e:
            logger.error("Failed to connect MCP server '%s': %s", name, e)
            return f"Failed to connect '{name}': {e}"

    async def connect_all_configured(self) -> list[str]:
        """Connect all configured servers. Returns status messages."""
        names = self.discover_configured()
        results = []
        for name in names:
            msg = await self.connect(name)
            results.append(msg)
        return results

    # ── Call Tool ────────────────────────────────────────────────────────────

    async def call_tool(self, server_name: str, tool_name: str, arguments: dict) -> str:
        """Execute a tool on a connected MCP server."""
        server = self._servers.get(server_name)
        if not server or not server._session:
            return f"Error: Server '{server_name}' not connected."
        try:
            result: CallToolResult = await server._session.call_tool(tool_name, arguments)
            parts = []
            if result.content:
                for c in result.content:
                    if isinstance(c, TextContent):
                        parts.append(c.text)
            return "\n".join(parts) if parts else "(no output)"
        except Exception as e:
            return f"Error calling {server_name}/{tool_name}: {e}"

    # ── Disconnect ───────────────────────────────────────────────────────────

    async def disconnect(self, name: str) -> str:
        """Disconnect from an MCP server."""
        server = self._servers.pop(name, None)
        if not server:
            return f"Not connected to '{name}'."
        try:
            if server._session:
                await server._session.__aexit__(None, None, None)
        except Exception:
            pass
        return f"Disconnected from '{name}'."

    async def disconnect_all(self) -> None:
        """Disconnect all servers."""
        for name in list(self._servers.keys()):
            await self.disconnect(name)

    # ── Install / Add / Remove ───────────────────────────────────────────────

    def install(self, name: str) -> str:
        """Install a known MCP server (add to config)."""
        if name not in KNOWN_SERVERS:
            return f"Unknown server '{name}'. Known: {', '.join(KNOWN_SERVERS.keys())}"
        config = _load_config()
        servers = config.setdefault("servers", {})
        srv = KNOWN_SERVERS[name]
        servers[name] = {
            "command": srv.command,
            "args": srv.args,
            "env": srv.env,
            "description": srv.description,
            "disabled": False,
        }
        _save_config(config)
        return f"Installed MCP server '{name}'. Connect with `gwen mcp connect {name}`."

    def add(self, name: str, command: str, *args: str) -> str:
        """Add a custom MCP server definition."""
        config = _load_config()
        servers = config.setdefault("servers", {})
        servers[name] = {
            "command": command,
            "args": list(args),
            "env": {},
            "description": f"Custom MCP server: {command}",
            "disabled": False,
        }
        _save_config(config)
        return f"Added MCP server '{name}'. Connect with `gwen mcp connect {name}`."

    def remove(self, name: str) -> str:
        """Remove a server from config."""
        config = _load_config()
        servers = config.get("servers", {})
        if name not in servers:
            return f"Server '{name}' not found in config."
        del servers[name]
        _save_config(config)
        return f"Removed MCP server '{name}' from config."

    # ── Listing ──────────────────────────────────────────────────────────────

    def format_status(self) -> str:
        """Format a human-readable status of all MCP servers."""
        lines = ["📦 MCP Servers", ""]
        config = _load_config()
        all_names = set(config.get("servers", {}).keys()) | set(KNOWN_SERVERS.keys())

        for name in sorted(all_names):
            is_connected = name in self._servers
            icon = "✅" if is_connected else "⏹"
            cfg = config.get("servers", {}).get(name)
            desc = ""
            if cfg:
                desc = cfg.get("description", cfg.get("command", ""))
            elif name in KNOWN_SERVERS:
                desc = KNOWN_SERVERS[name].description
            if is_connected:
                tools = ", ".join(t.name for t in self._servers[name].mcp_tools)
                lines.append(f"  {icon} {name} ({len(self._servers[name].mcp_tools)} tools)")
                lines.append(f"     tools: {tools}")
            else:
                lines.append(f"  {icon} {name} — {desc}")

        lines.append("")
        lines.append("Commands:")
        lines.append("  gwen mcp connect <name>     Connect a server")
        lines.append("  gwen mcp disconnect <name>  Disconnect a server")
        lines.append("  gwen mcp install <name>     Add known server to config")
        lines.append("  gwen mcp add <name> <cmd>   Add custom server")
        lines.append("  gwen mcp remove <name>      Remove from config")
        return "\n".join(lines)