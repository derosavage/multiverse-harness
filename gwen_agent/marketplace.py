"""
Gwen Marketplace — loads plugins from the agents marketplace
(https://github.com/wshobson/agents) and registers their agents,
skills, and commands as Fury tools.

Plugin structure expected:
  plugins/<name>/
    .claude-plugin/plugin.json       # Plugin manifest
    agents/<name>.md                 # Agent definitions (frontmatter + body)
    commands/<n>.md                  # Slash commands (frontmatter + body)
    skills/<n>/SKILL.md              # Skills with progressive disclosure
    skills/<n>/references/           # Supporting detail files
    skills/<n>/assets/              # Templates / assets
"""

import logging
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from fury import create_tool

from .tokenizer import count_tokens

logger = logging.getLogger("gwen.marketplace")


# ── Data Models ───────────────────────────────────────────────────────────────


@dataclass
class PluginManifest:
    """Contents of .claude-plugin/plugin.json."""
    name: str
    description: str
    version: str = "0.1.0"
    author: str = ""
    tags: List[str] = field(default_factory=list)


@dataclass
class AgentDef:
    """An agent defined in agents/<name>.md."""
    name: str
    description: str
    model: str = "inherit"
    tools: List[str] = field(default_factory=list)
    body: str = ""


@dataclass
class SkillDef:
    """A skill defined in skills/<n>/SKILL.md."""
    name: str
    description: str
    body: str = ""
    references: List[str] = field(default_factory=list)


@dataclass
class CommandDef:
    """A slash command defined in commands/<n>.md."""
    name: str
    description: str
    argument_hint: str = ""
    body: str = ""


@dataclass
class Plugin:
    """A loaded plugin with all its components."""
    manifest: PluginManifest
    path: str
    agents: List[AgentDef] = field(default_factory=list)
    skills: List[SkillDef] = field(default_factory=list)
    commands: List[CommandDef] = field(default_factory=list)


# ── Frontmatter Parser ────────────────────────────────────────────────────────


def parse_frontmatter(content: str) -> tuple[Dict[str, Any], str]:
    """Parse YAML-like frontmatter from markdown content."""
    lines = content.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, content

    end_idx = 1
    for end_idx in range(1, len(lines)):
        if lines[end_idx].strip() == "---":
            break
    else:
        return {}, content  # no closing ---

    frontmatter: Dict[str, Any] = {}
    for line in lines[1:end_idx]:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()
        if value.lower() in ("true", "false"):
            frontmatter[key] = value.lower() == "true"
        elif value.startswith("[") and value.endswith("]"):
            frontmatter[key] = [
                v.strip().strip("'\"") for v in value[1:-1].split(",")
            ]
        else:
            frontmatter[key] = value.strip("'\"")

    body = "\n".join(lines[end_idx + 1:]).strip()
    return frontmatter, body


# ── Plugin Scanner ────────────────────────────────────────────────────────────


def discover_plugins(marketplace_root: str) -> List[str]:
    """
    Scan a marketplace root directory for installable plugins.

    Returns a list of plugin directory paths that contain
    .claude-plugin/plugin.json.
    """
    root = Path(marketplace_root).expanduser().resolve()
    plugins_dir = root / "plugins"

    if not plugins_dir.is_dir():
        logger.warning("No plugins/ directory found at %s", plugins_dir)
        return []

    plugin_dirs: List[str] = []
    for entry in sorted(plugins_dir.iterdir()):
        if not entry.is_dir() or entry.name.startswith(".") or entry.name == "__pycache__":
            continue
        manifest_path = entry / ".claude-plugin" / "plugin.json"
        if manifest_path.is_file():
            plugin_dirs.append(str(entry))
        else:
            logger.debug("Skipping %s (no .claude-plugin/plugin.json)", entry.name)

    return plugin_dirs


# ── Plugin Loader ─────────────────────────────────────────────────────────────


def load_plugin(plugin_dir: str) -> Optional[Plugin]:
    """Load a single plugin from its directory path."""
    path = Path(plugin_dir)
    name = path.name

    # Load manifest
    manifest_path = path / ".claude-plugin" / "plugin.json"
    if not manifest_path.is_file():
        logger.error("Missing manifest for plugin '%s'", name)
        return None

    manifest = _load_manifest(manifest_path)

    plugin = Plugin(
        manifest=manifest,
        path=str(path),
    )

    # Discover agents/
    agents_dir = path / "agents"
    if agents_dir.is_dir():
        for agent_file in sorted(agents_dir.glob("*.md")):
            agent = _load_agent(agent_file)
            if agent:
                plugin.agents.append(agent)

    # Discover commands/
    commands_dir = path / "commands"
    if commands_dir.is_dir():
        for cmd_file in sorted(commands_dir.glob("*.md")):
            cmd = _load_command(cmd_file)
            if cmd:
                plugin.commands.append(cmd)

    # Discover skills/
    skills_dir = path / "skills"
    if skills_dir.is_dir():
        for skill_entry in sorted(skills_dir.iterdir()):
            if not skill_entry.is_dir():
                continue
            skill_file = skill_entry / "SKILL.md"
            if skill_file.is_file():
                skill = _load_skill(skill_file)
                if skill:
                    # Collect references
                    refs_dir = skill_entry / "references"
                    if refs_dir.is_dir():
                        for ref_file in sorted(refs_dir.glob("*.md")):
                            try:
                                skill.references.append(ref_file.read_text(encoding="utf-8"))
                            except OSError:
                                pass
                    plugin.skills.append(skill)

    logger.info(
        "Loaded plugin '%s': %d agents, %d skills, %d commands",
        name, len(plugin.agents), len(plugin.skills), len(plugin.commands),
    )
    return plugin


def _load_manifest(path: Path) -> PluginManifest:
    """Load a plugin.json manifest (minimal JSON parser)."""
    import json
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        data = {}
    return PluginManifest(
        name=data.get("name", path.parent.parent.name),
        description=data.get("description", ""),
        version=data.get("version", "0.1.0"),
        author=data.get("author", ""),
        tags=data.get("tags", []),
    )


def _load_agent(path: Path) -> Optional[AgentDef]:
    """Load an agent definition from a markdown file."""
    try:
        content = path.read_text(encoding="utf-8")
    except OSError:
        return None

    fm, body = parse_frontmatter(content)
    name = fm.get("name", path.stem)
    description = fm.get("description", "")
    if not description:
        return None

    return AgentDef(
        name=name,
        description=description,
        model=fm.get("model", "inherit"),
        tools=fm.get("tools", []),
        body=body,
    )


def _load_command(path: Path) -> Optional[CommandDef]:
    """Load a command definition from a markdown file."""
    try:
        content = path.read_text(encoding="utf-8")
    except OSError:
        return None

    fm, body = parse_frontmatter(content)
    name = fm.get("name", path.stem)
    description = fm.get("description", "")
    if not description:
        return None

    return CommandDef(
        name=name,
        description=description,
        argument_hint=fm.get("argument-hint", ""),
        body=body,
    )


def _load_skill(path: Path) -> Optional[SkillDef]:
    """Load a skill from SKILL.md."""
    try:
        content = path.read_text(encoding="utf-8")
    except OSError:
        return None

    fm, body = parse_frontmatter(content)
    name = fm.get("name", path.parent.name)
    description = fm.get("description", "")
    if not description:
        return None

    return SkillDef(
        name=name,
        description=description,
        body=body,
    )


# ── Marketplace Manager ──────────────────────────────────────────────────────


class MarketplaceManager:
    """
    Manages loading plugins from a marketplace clone and registering
    their components into GwenAgent.
    """

    def __init__(self, marketplace_root: Optional[str] = None):
        self.marketplace_root = marketplace_root or os.environ.get(
            "GWEN_MARKETPLACE", ""
        )
        self._plugins: Dict[str, Plugin] = {}

    @property
    def loaded_plugins(self) -> Dict[str, Plugin]:
        """All loaded plugins keyed by name."""
        return dict(self._plugins)

    def discover(self) -> List[str]:
        """Scan the marketplace root for available plugins."""
        if not self.marketplace_root:
            logger.warning("No marketplace root configured")
            return []
        return discover_plugins(self.marketplace_root)

    def load_all(self) -> List[str]:
        """Load all discoverable plugins. Returns list of loaded plugin names."""
        dirs = self.discover()
        names: List[str] = []
        for d in dirs:
            plugin = load_plugin(d)
            if plugin:
                self._plugins[plugin.manifest.name] = plugin
                names.append(plugin.manifest.name)
        return names

    def get_plugin(self, name: str) -> Optional[Plugin]:
        """Get a loaded plugin by name."""
        return self._plugins.get(name)

    def get_agent_tools(self) -> List[Any]:
        """
        Convert all loaded agents into Fury Tool objects.

        Each agent becomes a tool that, when called, injects the agent's
        knowledge back into the conversation context.
        """
        tools: List[Any] = []
        for plugin in self._plugins.values():
            for agent in plugin.agents:
                tool = self._agent_to_tool(agent, plugin)
                if tool:
                    tools.append(tool)
        return tools

    def get_skill_text(self) -> str:
        """
        Build a formatted skill registry string for the system prompt.
        """
        sections: List[str] = []
        for plugin in self._plugins.values():
            if not plugin.skills:
                continue
            lines = [f"## Plugin: {plugin.manifest.name}", ""]
            for skill in plugin.skills:
                lines.append(f"### {skill.name}")
                lines.append(f"  {skill.description}")
                if skill.references:
                    lines.append(f"  References: {len(skill.references)} files")
                lines.append("")
            sections.append("\n".join(lines))
        return "\n".join(sections)

    def _agent_to_tool(self, agent: AgentDef, plugin: Plugin) -> Optional[Any]:
        """Convert an agent definition into a Fury tool."""
        # Create a tool that injects the agent's knowledge when called
        agent_name = agent.name.replace("-", "_").replace(" ", "_")
        # Prefix with plugin name for uniqueness
        tool_id = f"{plugin.manifest.name}_{agent_name}"

        desc = agent.description
        if agent.model and agent.model != "inherit":
            desc += f" [Model: {agent.model}]"

        def make_executor(body: str):
            def execute(**kwargs) -> Dict[str, Any]:
                return {
                    "agent": agent.name,
                    "plugin": plugin.manifest.name,
                    "knowledge": body[:2000],  # First 2000 chars as summary
                    "detail_available": len(body) > 2000,
                }
            return execute

        return create_tool(
            id=tool_id,
            description=desc,
            execute=make_executor(agent.body),
            input_schema={"type": "object", "properties": {}, "required": []},
            output_schema={
                "type": "object",
                "properties": {
                    "agent": {"type": "string"},
                    "plugin": {"type": "string"},
                    "knowledge": {"type": "string"},
                    "detail_available": {"type": "boolean"},
                },
            },
        )

    def build_marketplace_prompt(self) -> str:
        """
        Build the marketplace section for Gwen's system prompt.
        """
        if not self._plugins:
            return ""

        lines = [
            "## 📦 Marketplace Plugins Loaded",
            "",
            f"The following {len(self._plugins)} plugins are available from the agent marketplace:",
            "",
        ]
        for name, plugin in sorted(self._plugins.items()):
            lines.append(f"- **{name}**: {plugin.manifest.description}")
            if plugin.agents:
                agent_names = [a.name for a in plugin.agents]
                lines.append(f"  - Agents: {', '.join(agent_names)}")
            if plugin.skills:
                skill_names = [s.name for s in plugin.skills]
                lines.append(f"  - Skills: {', '.join(skill_names)}")
            if plugin.commands:
                cmd_names = [c.name for c in plugin.commands]
                lines.append(f"  - Commands: {', '.join(cmd_names)}")
            lines.append("")

        lines.append(
            "Each agent tool can be called when its domain expertise is needed. "
            "It will return the relevant knowledge and context."
        )
        return "\n".join(lines)