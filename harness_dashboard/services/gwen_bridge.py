"""
Gwen Bridge — connects the Fury-powered GwenAgent to the dashboard SocketIO layer.

Provider selection: set LLM_PROVIDER env var to one of:
  openrouter, openai, google, deepseek, grok, atlascloud, minimax, custom, ollama, local

See gwen_agent/providers.py for full provider registry.
"""

import asyncio
import logging
import os
from typing import Any, AsyncGenerator, Dict, Optional

from gwen_agent import GwenAgent
from gwen_agent.caveman import get_config as caveman_get_config, get_prompt_section, list_levels as caveman_list_levels, format_stats as caveman_format_stats
from gwen_agent.providers import get_provider_config, ProviderConfig, PROVIDER_REGISTRY, list_providers

logger = logging.getLogger("gwen_bridge")

# Cached provider config + singleton agent
_current_provider: Optional[ProviderConfig] = None
_agent: Optional[GwenAgent] = None


def get_provider() -> ProviderConfig:
    """Get current provider config (cached)."""
    global _current_provider
    if _current_provider is None:
        _current_provider = get_provider_config()
    return _current_provider


def get_agent() -> GwenAgent:
    """Get or create the singleton GwenAgent instance using provider config."""
    global _agent
    if _agent is None:
        cfg = get_provider()
        _agent = GwenAgent(
            model=cfg.model,
            base_url=cfg.base_url,
            api_key=cfg.api_key,
            generation_params=cfg.generation_params,
            context_window=cfg.context_window,
            suppress_logs=True,
        )
        logger.info(
            "GwenAgent initialized: provider=%s model=%s base_url=%s",
            cfg.provider, cfg.model, cfg.base_url,
        )
    return _agent


def switch_provider(provider_name: str) -> ProviderConfig:
    """Switch to a different provider and reset the agent."""
    global _agent, _current_provider

    cfg = get_provider_config(provider_name)
    # Validate: required fields must be non-empty
    if not cfg.base_url:
        raise ValueError(f"Provider '{provider_name}' has no base_url configured. Set {provider_name.upper()}_API_URL.")
    if not cfg.model:
        raise ValueError(f"Provider '{provider_name}' has no model configured. Set {provider_name.upper()}_MODEL.")

    _current_provider = cfg
    _agent = GwenAgent(
        model=cfg.model,
        base_url=cfg.base_url,
        api_key=cfg.api_key,
        generation_params=cfg.generation_params,
        context_window=cfg.context_window,
        suppress_logs=True,
    )
    logger.info(
        "Switched provider: %s → model=%s base_url=%s",
        cfg.provider, cfg.model, cfg.base_url,
    )
    return cfg


def reset_agent() -> None:
    """Force re-initialization on next call."""
    global _agent, _current_provider
    _agent = None
    _current_provider = None


def get_provider_info() -> dict:
    """Return current provider info for dashboard display."""
    cfg = get_provider()
    return {
        "provider": cfg.provider,
        "model": cfg.model,
        "base_url": cfg.base_url,
        "available": sorted(PROVIDER_REGISTRY.keys()),
    }


class GwenStreamingChat:
    """
    Manages a single streaming chat session, bridging GwenAgent's async
    generator into a format the SocketIO event loop can emit.
    """

    def __init__(self, agent: GwenAgent):
        self._agent = agent
        self._runner_task: Optional[asyncio.Task] = None

    async def stream(
        self,
        message: str,
        reasoning: bool = True,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Stream a chat response event-by-event.

        Yields dicts with:
          type: "content" | "reasoning" | "tool_ui" | "tool_call" | "done" | "error"
          text, data: varies by type
        """
        try:
            async for event in self._agent.chat(
                user_input=message,
                reasoning=reasoning,
            ):
                yield event
        except Exception as exc:
            logger.exception("Gwen streaming error")
            yield {"type": "error", "text": str(exc)}
