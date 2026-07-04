"""MCP Gateway Registry — loads MCP server definitions from the
derosavage/mcp-gateway-registry repo (https://github.com/derosavage/mcp-gateway-registry).

Each server is a JSON file in registry/servers/<name>.json with:
  server_name, description, proxy_pass_url, auth_scheme
  tool_list: [name, parsed_description, schema]
  metadata: team, owner, compliance, environment

The registry provides dynamic service discovery for MCP tools
routed through the MCP Gateway proxy.
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

from fury import create_tool

logger = logging.getLogger("gwen.registry")

# ── Data Models ───────────────────────────────────────────────────────────────


@dataclass
class RegistryToolDef:
    """A single tool defined in the registry."""
    name: str
    description: str
    schema: dict
    server_name: str = ""


@dataclass
class RegistryServerDef:
    """A server registered in the gateway registry."""
    server_name: str
    description: str
    path: str
    proxy_pass_url: str
    auth_scheme: str = "none"
    tags: list[str] = field(default_factory=list)
    num_tools: int = 0
    license: str = ""
    metadata: dict = field(default_factory=dict)
    tool_list: list[RegistryToolDef] = field(default_factory=list)
    enabled: bool = True


# ── Repository URLs ───────────────────────────────────────────────────────────

REGISTRY_REPO = "derosavage/mcp-gateway-registry"
REGISTRY_BRANCH = "main"
RAW_BASE = f"https://raw.githubusercontent.com/{REGISTRY_REPO}/{REGISTRY_BRANCH}"
API_BASE = f"https://api.github.com/repos/{REGISTRY_REPO}"
SERVERS_LIST_URL = f"{API_BASE}/contents/registry/servers?ref={REGISTRY_BRANCH}"
SERVERS_RAW_URL = f"{RAW_BASE}/registry/servers"


# ── Local Cache ───────────────────────────────────────────────────────────────

CACHE_DIR = Path.home() / ".cache" / "gwen" / "registry"
CACHE_FILE = CACHE_DIR / "servers.json"


def _ensure_cache() -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)


def _load_cache() -> list[dict]:
    _ensure_cache()
    if CACHE_FILE.exists():
        try:
            return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
    return []


def _save_cache(servers: list[dict]) -> None:
    _ensure_cache()
    CACHE_FILE.write_text(json.dumps(servers, indent=2, ensure_ascii=False), encoding="utf-8")


# ── HTTP Fetch ────────────────────────────────────────────────────────────────


def _http_get(url: str, timeout: int = 15) -> Optional[Any]:
    """Fetch JSON from URL with error handling."""
    try:
        resp = httpx.get(url, timeout=timeout, follow_redirects=True)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        logger.debug("HTTP fetch error %s: %s", url, e)
        return None


# ── Registry Fetcher ──────────────────────────────────────────────────────────


def fetch_server_list() -> list[str]:
    """Fetch list of server JSON filenames from the registry repo."""
    data = _http_get(SERVERS_LIST_URL)
    if not data or not isinstance(data, list):
        logger.warning("Could not fetch server list from registry")
        return []
    return [f["name"] for f in data if f["name"].endswith(".json")]


def fetch_server_json(filename: str) -> Optional[dict]:
    """Fetch a single server JSON definition."""
    return _http_get(f"{SERVERS_RAW_URL}/{filename}")


def load_registry(use_cache: bool = True) -> list[RegistryServerDef]:
    """Load all servers from the MCP Gateway registry.

    Fetches from GitHub, caches locally, and returns parsed server definitions.

    Args:
        use_cache: If True, serve from cache when network fails

    Returns:
        List of parsed RegistryServerDef objects
    """
    filenames = fetch_server_list()

    if not filenames:
        if use_cache:
            cached = _load_cache()
            if cached:
                logger.info("Loading %d servers from cache", len(cached))
                return [_parse_server_dict(s) for s in cached]
        logger.warning("No registry servers found (network may be down)")
        return []

    servers: list[RegistryServerDef] = []
    raw_dicts: list[dict] = []

    for filename in filenames:
        raw = fetch_server_json(filename)
        if not raw:
            continue
        try:
            server = _parse_server_dict(raw)
            servers.append(server)
            raw_dicts.append(raw)
        except Exception as e:
            logger.warning("Failed to parse %s: %s", filename, e)

    # Cache for offline use
    if raw_dicts:
        _save_cache(raw_dicts)

    logger.info("Loaded %d servers from MCP Gateway registry", len(servers))
    return servers


def _parse_server_dict(raw: dict) -> RegistryServerDef:
    """Parse a raw JSON dict into a RegistryServerDef."""
    tool_list_raw = raw.get("tool_list", [])
    tools: list[RegistryToolDef] = []
    for t in tool_list_raw:
        tools.append(RegistryToolDef(
            name=t.get("name", "unknown"),
            description=_format_desc(t.get("parsed_description", {})),
            schema=t.get("schema", {"type": "object", "properties": {}}),
            server_name=raw.get("server_name", ""),
        ))

    return RegistryServerDef(
        server_name=raw.get("server_name", ""),
        description=raw.get("description", ""),
        path=raw.get("path", "/"),
        proxy_pass_url=raw.get("proxy_pass_url", ""),
        auth_scheme=raw.get("auth_scheme", "none"),
        tags=raw.get("tags", []),
        num_tools=raw.get("num_tools", len(tools)),
        license=raw.get("license", ""),
        metadata=raw.get("metadata", {}),
        tool_list=tools,
    )


def _format_desc(parsed: dict) -> str:
    parts = []
    if parsed.get("main"):
        parts.append(parsed["main"])
    if parsed.get("args"):
        parts.append(f"Args: {parsed['args']}")
    if parsed.get("returns"):
        parts.append(f"Returns: {parsed['returns']}")
    if parsed.get("raises"):
        parts.append(f"Raises: {parsed['raises']}")
    return " | ".join(parts)


# ── Fury Tool Factory ─────────────────────────────────────────────────────────


def registry_servers_to_tools(
    servers: list[RegistryServerDef],
    gateway_base_url: Optional[str] = None,
) -> list[Any]:
    """Convert registry server definitions to Fury Tool objects.

    Each tool routes through the MCP Gateway proxy when called.

    Args:
        servers: Registry server definitions
        gateway_base_url: Gateway URL (env MCP_GATEWAY_URL or default)

    Returns:
        List of Fury Tool objects the LLM can call
    """
    base = (gateway_base_url or os.environ.get("MCP_GATEWAY_URL", "http://localhost:8000")).rstrip("/")
    tools: list[Any] = []

    for server in servers:
        for tool_def in server.tool_list:
            tool = _registry_tool_to_fury(tool_def, server.path, base)
            tools.append(tool)

    return tools


def _registry_tool_to_fury(tool: RegistryToolDef, server_path: str, gateway_base: str) -> Any:
    """Convert a registry tool to a Fury Tool that calls the gateway."""
    tool_id = f"gateway_{tool.name}"
    gateway_endpoint = f"{gateway_base}{server_path.rstrip('/')}/{tool.name}"

    def make_executor(endpoint: str, schema: dict):
        def execute(**kwargs: Any) -> dict:
            """Execute by sending request through MCP Gateway."""
            try:
                resp = httpx.post(
                    endpoint,
                    json={"params": kwargs},
                    timeout=30,
                )
                resp.raise_for_status()
                return {"result": resp.json()}
            except Exception as e:
                return {"error": str(e)}
        return execute

    return create_tool(
        id=tool_id,
        description=tool.description,
        execute=make_executor(gateway_endpoint, tool.schema),
        input_schema=tool.schema.get("properties", tool.schema),
        output_schema={"type": "object"},
    )


# ── Registry Manager ──────────────────────────────────────────────────────────


class RegistryManager:
    """Manages loading and connecting to MCP Gateway registry servers."""

    def __init__(self, gateway_url: Optional[str] = None):
        self._gateway_url = gateway_url or os.environ.get("MCP_GATEWAY_URL", "http://localhost:8000")
        self._servers: list[RegistryServerDef] = []
        self._fury_tools: list[Any] = []

    @property
    def servers(self) -> list[RegistryServerDef]:
        return list(self._servers)

    @property
    def fury_tools(self) -> list[Any]:
        return list(self._fury_tools)

    def load(self, use_cache: bool = True) -> int:
        """Load all servers from registry and create Fury tools.

        Returns:
            Number of tools loaded
        """
        self._servers = load_registry(use_cache=use_cache)
        self._fury_tools = registry_servers_to_tools(self._servers, self._gateway_url)
        tool_count = len(self._fury_tools)
        logger.info("Registry loaded: %d servers, %d tools", len(self._servers), tool_count)
        return tool_count

    def format_status(self) -> str:
        """Format registry status for display."""
        if not self._servers:
            return "📦 MCP Gateway Registry: no servers loaded"
        lines = [f"📦 MCP Gateway Registry ({len(self._servers)} servers, {len(self._fury_tools)} tools)", ""]
        for s in self._servers:
            lines.append(f"  {s.server_name}")
            lines.append(f"    path: {s.path}  auth: {s.auth_scheme}")
            for t in s.tool_list:
                lines.append(f"    tool: {t.name}")
            lines.append("")
        lines.append(f"Gateway: {self._gateway_url}")
        return "\n".join(lines)