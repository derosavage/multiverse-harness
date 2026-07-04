"""Gwen - A Fury-powered AI agent harness."""

from .agent import GwenAgent
from .caveman import CavemanConfig, CavemanStatsTracker, CAVEMAN_LEVELS
from .marketplace import MarketplaceManager, Plugin, AgentDef, SkillDef, CommandDef
from .personality import GWEN_SOUL, build_gwen_prompt
from .providers import get_provider_config, ProviderConfig, PROVIDER_REGISTRY
from .tokenizer import (
    count_tokens,
    count_messages,
    estimate_cost,
    format_cost,
    get_tokenizer,
)

__version__ = "0.1.0"
__all__ = [
    "GwenAgent",
    "GWEN_SOUL",
    "build_gwen_prompt",
    "get_provider_config",
    "ProviderConfig",
    "PROVIDER_REGISTRY",
]