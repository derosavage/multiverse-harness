"""
Exact token counting for Gwen using huggingface/tokenizers.

Provides per-provider tokenizer resolution, exact count(),
and cost estimation. Falls back to character-based heuristics
when a provider-specific tokenizer isn't available.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any, Dict, Optional

from tokenizers import Tokenizer

logger = logging.getLogger("gwen.tokenizer")

# ── Provider → Tokenizer Mapping ─────────────────────────────────────────────

# Maps provider names to their canonical HuggingFace tokenizer repos
PROVIDER_TOKENIZERS: Dict[str, Optional[str]] = {
    "openrouter": "Xenova/cl100k_base",
    "openai": "Xenova/cl100k_base",
    "deepseek": "Xenova/cl100k_base",      # DeepSeek uses GPT-style tokenizer
    "grok": "Xenova/cl100k_base",          # xAI Grok uses GPT-style
    "atlascloud": "Xenova/cl100k_base",
    "minimax": "Xenova/cl100k_base",
    "google": "Xenova/gemini-tokenizer",   # Gemini SentencePiece
    "custom": "Xenova/cl100k_base",
    "ollama": "Xenova/cl100k_base",        # Depends on model loaded
    "local": None,                         # Model-specific tokenizer.json
}

# Tokenizer cache — avoid re-loading on every call
_tokenizer_cache: Dict[str, Optional[Tokenizer]] = {}

# Pricing per 1M tokens (approximate, in USD)
PROVIDER_PRICES: Dict[str, Dict[str, float]] = {
    "openrouter": {"input": 1.50, "output": 7.50},   # varies by model
    "openai": {"input": 2.50, "output": 10.00},
    "google": {"input": 0.75, "output": 3.00},
    "deepseek": {"input": 0.27, "output": 1.10},
    "grok": {"input": 1.50, "output": 6.00},
    "atlascloud": {"input": 1.50, "output": 7.50},
    "minimax": {"input": 1.00, "output": 4.00},
    "custom": {"input": 0.00, "output": 0.00},
    "ollama": {"input": 0.00, "output": 0.00},
    "local": {"input": 0.00, "output": 0.00},
}


# ── Tokenizer Resolution ─────────────────────────────────────────────────────


def resolve_tokenizer(provider: str, model_path: Optional[str] = None) -> Optional[Tokenizer]:
    """
    Resolve a tokenizer for the given provider.

    1. For 'local' provider: looks for tokenizer.json at model_path
    2. For remote providers: loads from HuggingFace hub (cached)
    3. Falls back to None (character-based estimate)

    Args:
        provider: Provider name (openai, local, gemini, etc.)
        model_path: Path to model directory (used by local provider)

    Returns:
        Tokenizer instance or None (fallback to heuristic)
    """
    cache_key = f"{provider}:{model_path or ''}"
    if cache_key in _tokenizer_cache:
        return _tokenizer_cache[cache_key]

    tokenizer: Optional[Tokenizer] = None

    # 1. Local provider — load tokenizer.json from disk
    if provider == "local" and model_path:
        tokenizer_path = Path(model_path) / "tokenizer.json"
        if tokenizer_path.is_file():
            try:
                tokenizer = Tokenizer.from_file(str(tokenizer_path))
                logger.info("Loaded local tokenizer from %s", tokenizer_path)
            except Exception as e:
                logger.warning("Failed to load local tokenizer: %s", e)

    # 2. Remote provider (openai, openrouter, deepseek, grok, etc.)
    hf_repo = PROVIDER_TOKENIZERS.get(provider)
    if hf_repo and tokenizer is None:
        try:
            tokenizer = Tokenizer.from_pretrained(hf_repo)
            logger.info("Loaded tokenizer %s for provider '%s'", hf_repo, provider)
        except Exception as e:
            logger.debug("Could not load %s: %s. Falling back.", hf_repo, e)

    # 3. Fallback for 'local' if no path given — try common locations
    if provider == "local" and tokenizer is None:
        for guess in [
            "./tokenizer.json",
            "../model/tokenizer.json",
            os.path.expanduser("~/.cache/huggingface/hub/tokenizer.json"),
        ]:
            p = Path(guess)
            if p.is_file():
                try:
                    tokenizer = Tokenizer.from_file(str(p))
                    logger.info("Loaded local tokenizer from %s", p)
                    break
                except Exception:
                    continue

    _tokenizer_cache[cache_key] = tokenizer
    return tokenizer


def get_tokenizer(provider: str, model_path: Optional[str] = None) -> Optional[Tokenizer]:
    """Public API: get a tokenizer for the given provider."""
    return resolve_tokenizer(provider, model_path)


# ── Counting ─────────────────────────────────────────────────────────────────


def count_tokens(text: str, provider: str = "local", model_path: Optional[str] = None) -> int:
    """
    Count tokens in text using the provider's tokenizer.

    Falls back to character-based estimate (text length // 4) when
    no matching tokenizer is available.

    Args:
        text: The text to count tokens for
        provider: Provider name for tokenizer selection
        model_path: Model path (for local providers)

    Returns:
        Exact token count (or best estimate)
    """
    if not text:
        return 0

    tokenizer = get_tokenizer(provider, model_path)
    if tokenizer:
        try:
            return len(tokenizer.encode(text).ids)
        except Exception:
            pass

    # Fallback: character-based estimate
    return max(1, len(text) // 4)


def count_messages(messages: list[dict], provider: str = "local") -> int:
    """
    Count tokens across a list of message dicts (OpenAI format).

    Args:
        messages: List of {"role": ..., "content": ...} dicts
        provider: Provider name

    Returns:
        Total token count
    """
    total = 0
    for msg in messages:
        total += 4  # message overhead
        total += count_tokens(str(msg.get("role", "")), provider)
        content = msg.get("content", "")
        if isinstance(content, str):
            total += count_tokens(content, provider)
        elif isinstance(content, list):
            for part in content:
                if isinstance(part, dict):
                    total += count_tokens(str(part.get("text", "")), provider)
    total += 2  # assistant overhead
    return total


# ── Cost Estimation ──────────────────────────────────────────────────────────


def estimate_cost(
    input_tokens: int,
    output_tokens: int,
    provider: str = "local",
) -> float:
    """
    Estimate USD cost for a request.

    Args:
        input_tokens: Number of input/prompt tokens
        output_tokens: Number of output/completion tokens
        provider: Provider name

    Returns:
        Cost in USD (0.0 for free providers)
    """
    prices = PROVIDER_PRICES.get(provider, PROVIDER_PRICES["local"])
    input_cost = (input_tokens / 1_000_000) * prices["input"]
    output_cost = (output_tokens / 1_000_000) * prices["output"]
    return round(input_cost + output_cost, 6)


def estimate_cost_from_text(
    input_text: str,
    output_text: str,
    provider: str = "local",
) -> float:
    """Estimate cost from raw text (counts tokens then prices)."""
    input_tokens = count_tokens(input_text, provider)
    output_tokens = count_tokens(output_text, provider)
    return estimate_cost(input_tokens, output_tokens, provider)


# ── Utility ──────────────────────────────────────────────────────────────────


def format_cost(cost: float) -> str:
    """Format a USD cost for display."""
    if cost <= 0:
        return "$0.00"
    if cost < 0.01:
        return f"${cost:.6f}"
    if cost < 1:
        return f"${cost:.4f}"
    return f"${cost:.2f}"


def list_available_tokenizers() -> str:
    """Return formatted list of providers and their tokenizer status."""
    lines = ["Tokenizer Status:", ""]
    for provider in sorted(PROVIDER_TOKENIZERS.keys()):
        hf_repo = PROVIDER_TOKENIZERS[provider] or "local file (tokenizer.json)"
        prices = PROVIDER_PRICES.get(provider, {"input": 0, "output": 0})
        if prices["input"] == 0 and prices["output"] == 0:
            cost_str = "free"
        else:
            cost_str = f"${prices['input']:.2f}i/${prices['output']:.2f}o per 1M"
        lines.append(f"  {provider:12s} → {hf_repo}")
        lines.append(f"  {'':12s}   {cost_str}")
        # Check if cached
        tokenizer = _tokenizer_cache.get(f"{provider}:")
        status = "✓ cached" if tokenizer else "— not loaded"
        lines.append(f"  {'':12s}   {status}")
        lines.append("")
    return "\n".join(lines)