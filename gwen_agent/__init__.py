"""Gwen - A Fury-powered AI agent harness."""

from .agent import GwenAgent
from .personality import GWEN_SOUL, build_gwen_prompt

__version__ = "0.1.0"
__all__ = ["GwenAgent", "GWEN_SOUL", "build_gwen_prompt"]