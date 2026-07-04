"""
Gwen Bridge — connects the Fury-powered GwenAgent to the dashboard SocketIO layer.

This service instantiates a GwenAgent and exposes an async generator that the
dashboard's SocketIO event handlers consume for real-time streaming chat.
"""

import asyncio
import logging
import os
from typing import Any, AsyncGenerator, Dict, Optional

from gwen_agent import GwenAgent

logger = logging.getLogger("gwen_bridge")

# Singleton agent instance
_agent: Optional[GwenAgent] = None


def get_agent() -> GwenAgent:
    """Get or create the singleton GwenAgent instance."""
    global _agent
    if _agent is None:
        model = os.environ.get("GWEN_MODEL", "unsloth/GLM-4.6V-Flash-GGUF:Q8_0")
        base_url = os.environ.get("GWEN_BASE_URL", "http://127.0.0.1:8080/v1")
        api_key = os.environ.get("GWEN_API_KEY", "")

        _agent = GwenAgent(
            model=model,
            base_url=base_url,
            api_key=api_key,
            generation_params={"temperature": 0.2, "max_tokens": 1024},
            context_window=8192,
            suppress_logs=True,
        )
        logger.info(
            "GwenAgent initialized: model=%s base_url=%s",
            model,
            base_url,
        )
    return _agent


def reset_agent() -> None:
    """Force re-initialization on next call."""
    global _agent
    _agent = None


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