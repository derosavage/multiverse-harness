"""GwenAgent — the core Fury-powered agent wrapper with tools and memory."""

import logging
import os
from typing import Any, AsyncGenerator, Dict, List, Optional

from termcolor import cprint

from fury import Agent, HistoryManager

from .caveman import (
    activate as caveman_activate,
    get_config as caveman_config,
    get_prompt_section as caveman_prompt_section,
    format_stats as caveman_stats,
    list_levels as caveman_levels,
)
from .marketplace import MarketplaceManager
from .memory import load_context_files, read_memory, write_memory
from .personality import build_gwen_prompt
from .tools import get_gwen_tools

logger = logging.getLogger("gwen")


def format_token_count(count: int) -> str:
    """Format a token count for human-readable display."""
    if count < 1000:
        return str(count)
    if count < 10000:
        return f"{count / 1000:.1f}k"
    if count < 1000000:
        return f"{round(count / 1000)}k"
    if count < 10000000:
        return f"{count / 1000000:.1f}M"
    return f"{round(count / 1000000)}M"


class GwenAgent:
    """
    Gwen — a Fury-powered AI agent with personality, tools, and memory.

    Wraps fury.Agent with Gwen's identity, filesystem tools, history management
    with auto-compaction, and MEMORY.md / SOUL.md context injection.
    """

    def __init__(
        self,
        model: str,
        base_url: str = "http://127.0.0.1:8080/v1",
        api_key: str = "",
        system_prompt_override: Optional[str] = None,
        generation_params: Optional[Dict[str, Any]] = None,
        max_tool_rounds: int = 50,
        parallel_tool_calls: bool = True,
        context_window: int = 8192,
        client_options: Optional[Dict[str, Any]] = None,
        suppress_logs: bool = False,
        no_memory: bool = False,
        marketplace_path: Optional[str] = None,
    ):
        self.model = model
        self.base_url = base_url
        self.no_memory = no_memory

        # Load marketplace plugins (before building system prompt so it includes them)
        self._marketplace = MarketplaceManager(marketplace_root=marketplace_path)
        loaded = self._marketplace.load_all()
        if loaded:
            logger.info("Loaded %d marketplace plugins: %s", len(loaded), ", ".join(loaded))

        # Build the system prompt
        self.system_prompt = system_prompt_override or self._build_system_prompt()

        # Load tools (filesystem + marketplace agents)
        self._tools = get_gwen_tools()
        marketplace_tools = self._marketplace.get_agent_tools()
        self._tools.extend(marketplace_tools)
        if marketplace_tools:
            logger.info("Registered %d marketplace agent tools", len(marketplace_tools))

        # Create the Fury Agent
        self._agent = Agent(
            model=model,
            system_prompt=self.system_prompt,
            tools=self._tools,
            base_url=base_url,
            api_key=api_key,
            generation_params=generation_params or {"temperature": 0.2},
            max_tool_rounds=max_tool_rounds,
            parallel_tool_calls=parallel_tool_calls,
            client_options=client_options,
            suppress_logs=suppress_logs,
        )

        # History manager with auto-compaction
        self._history_manager = HistoryManager(
            agent=self._agent,
            context_window=context_window,
        )

        self._history: List[Dict[str, Any]] = []

    # ── System Prompt ─────────────────────────────────────────────────────────

    def _build_system_prompt(self) -> str:
        """Build Gwen's system prompt with context files."""
        cwd = os.getcwd()
        context_files = load_context_files() if not self.no_memory else []
        marketplace_section = self._marketplace.build_marketplace_prompt() if self._marketplace.loaded_plugins else ""
        caveman_section = caveman_prompt_section()
        return build_gwen_prompt(
            cwd=cwd,
            context_files=context_files,
            marketplace_section=marketplace_section,
            caveman_section=caveman_section,
        )

    # ── Properties ────────────────────────────────────────────────────────────

    @property
    def fury_agent(self) -> Agent:
        """Access the underlying Fury Agent directly."""
        return self._agent

    @property
    def history(self) -> List[Dict[str, Any]]:
        """Current conversation history."""
        return self._history

    @history.setter
    def history(self, value: List[Dict[str, Any]]) -> None:
        self._history = value

    # ── Chat Interface ────────────────────────────────────────────────────────

    async def chat(
        self,
        user_input: str,
        reasoning: bool = False,
        prune_unfinished_sentences: bool = False,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Send a message and stream the response events.

        Yields dicts with keys:
        - type: "content" | "reasoning" | "tool_ui" | "tool_call" | "done"
        - text: the text content (for content/reasoning)
        - data: structured data (for tool events)
        """
        # Add user message to history
        await self._history_manager.add({"role": "user", "content": user_input})

        runner = self._agent.runner()
        buffer: List[str] = []

        async for event in self._agent.chat(
            history=self._history_manager.history,
            reasoning=reasoning,
            prune_unfinished_sentences=prune_unfinished_sentences,
        ):
            if event.tool_ui:
                yield {"type": "tool_ui", "data": event.tool_ui}

            if event.tool_call:
                yield {
                    "type": "tool_call",
                    "data": {
                        "tool_name": event.tool_call.tool_name,
                        "arguments": event.tool_call.arguments,
                        "result": event.tool_call.result,
                    },
                }

            if event.reasoning:
                yield {"type": "reasoning", "text": event.reasoning}

            if event.content:
                buffer.append(event.content)
                yield {"type": "content", "text": event.content}

        # Add assistant response to history
        full_response = "".join(buffer)
        await self._history_manager.add(
            {"role": "assistant", "content": full_response}
        )

        # Yield context usage
        context_tokens, context_percent = self._history_manager.get_context_usage()
        yield {
            "type": "done",
            "data": {
                "tokens": context_tokens,
                "percent": context_percent,
                "response": full_response,
            },
        }

    async def ask(
        self,
        user_input: str,
        reasoning: bool = False,
        prune_unfinished_sentences: bool = False,
    ) -> str:
        """Send a message and return the full text response."""
        response_parts: List[str] = []
        async for event in self.chat(
            user_input=user_input,
            reasoning=reasoning,
            prune_unfinished_sentences=prune_unfinished_sentences,
        ):
            if event.get("type") == "content":
                response_parts.append(event.get("text", ""))
        return "".join(response_parts)

    # ── CLI Chat Loop ─────────────────────────────────────────────────────────

    async def interactive_chat(self, reasoning: bool = True) -> None:
        """Run an interactive chat loop in the terminal."""
        self._show_banner()

        while True:
            try:
                user_input = input("\n🕸️  \033[1mYou:\033[0m ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n\nLater, spider. 🕸️")
                break

            if not user_input:
                continue

            # Handle special commands
            if user_input.lower() in ("/exit", "/quit", "/q"):
                print("Later, spider. 🕸️")
                break
            if user_input.lower() == "/memory":
                mem = read_memory()
                if mem:
                    cprint("📝 Current Memory:", "yellow")
                    print(mem)
                else:
                    cprint("📝 No memory stored yet.", "yellow")
                continue
            if user_input.lower().startswith("/remember "):
                entry = user_input[len("/remember "):].strip()
                result = write_memory(entry)
                cprint(f"🧠 {result}", "cyan")
                continue
            if user_input.lower() == "/clear":
                self._history = []
                self._history_manager = HistoryManager(agent=self._agent)
                cprint("🧹 History cleared.", "yellow")
                continue
            if user_input.lower() == "/caveman":
                print(caveman_levels())
                continue
            if user_input.lower().startswith("/caveman "):
                level = user_input[len("/caveman "):].strip()
                msg = caveman_activate(level)
                cprint(f"  {msg}", "yellow")
                # Rebuild system prompt with caveman section
                self._agent._system_prompt = self._build_system_prompt()
                continue
            if user_input.lower() == "/caveman-stats":
                print(caveman_stats())
                continue
            if user_input.lower() == "/help":
                self._show_help()
                continue

            # Stream the response
            last_stream_kind = None
            async for event in self.chat(
                user_input=user_input,
                reasoning=reasoning,
            ):
                if event["type"] == "tool_ui":
                    if last_stream_kind in {"content", "reasoning"}:
                        print()
                    last_stream_kind = "tool_ui"
                    cprint(f"  {event['data'].title}", "cyan")

                elif event["type"] == "reasoning":
                    if last_stream_kind in {"content", "tool_ui"}:
                        print()
                    last_stream_kind = "reasoning"
                    cprint(event["text"], "grey", end="", flush=True)

                elif event["type"] == "content":
                    if last_stream_kind in {"reasoning", "tool_ui"}:
                        print()
                    last_stream_kind = "content"
                    print(event["text"], end="", flush=True)

                elif event["type"] == "done":
                    data = event["data"]
                    cprint(
                        f"\n\n[Context: {format_token_count(data['tokens'])} "
                        f"({data['percent']:.1f}%)]",
                        "blue",
                    )

    # ── Private Helpers ───────────────────────────────────────────────────────

    def _show_banner(self) -> None:
        """Display the startup banner."""
        print(
            """
    ╔══════════════════════════════════════╗
    ║                                      ║
    ║     🕸️  Gwen — AI Agent Harness     ║
    ║                                      ║
    ║    Powered by Fury Agent Library     ║
    ║                                      ║
    ╚══════════════════════════════════════╝
            """
        )
        print(f"  Model: {self.model}")
        print(f"  Base URL: {self.base_url}")
        print(f"  Working dir: {os.getcwd()}")
        print(f"  Type /help for commands, /quit to exit")
        # Show available tools
        tool_names = [t.name for t in self._tools]
        print(f"  Tools: {', '.join(tool_names)}")

    def _show_help(self) -> None:
        """Show help text."""
        print(
            """
    Commands:
      /help           Show this help
      /quit, /exit    Exit the chat
      /clear          Clear conversation history
      /memory         Show saved memory (MEMORY.md)
      /remember ...   Save a note to memory
      /caveman        Show caveman mode levels
      /caveman <lvl>  Activate caveman mode (off/lite/full/ultra/wenyan)
      /caveman-stats  Show token savings

    Press Ctrl+C or Ctrl+D to exit at any time.
            """
        )