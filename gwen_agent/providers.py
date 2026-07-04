"""
Multi-provider LLM configuration for Gwen.

Reads LLM_PROVIDER from the environment and resolves the correct
model, base_url, and api_key for the selected provider.
"""

import os
from dataclasses import dataclass, field
from typing import Dict, Optional


@dataclass
class ProviderConfig:
    """Resolved provider configuration."""
    provider: str
    model: str
    base_url: str
    api_key: str = ""
    generation_params: Dict = field(default_factory=lambda: {"temperature": 0.2, "max_tokens": 2048})
    context_window: int = 32768


# ── Provider Definitions ──────────────────────────────────────────────────────

PROVIDER_REGISTRY: Dict[str, Dict[str, str]] = {
    "openrouter": {
        "base_url": "https://openrouter.ai/api/v1",
        "api_key_env": "OPENROUTER_API_KEY",
        "model_env": "OPENROUTER_MODEL",
        "default_model": "openai/gpt-4o",
    },
    "openai": {
        "base_url": "https://api.openai.com/v1",
        "api_key_env": "OPENAI_API_KEY",
        "model_env": "OPENAI_MODEL",
        "default_model": "gpt-4o",
    },
    "google": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "api_key_env": "GOOGLE_API_KEY",
        "model_env": "GOOGLE_MODEL",
        "default_model": "gemini-2.0-flash",
    },
    "deepseek": {
        "base_url": "https://api.deepseek.com/v1",
        "api_key_env": "DEEPSEEK_API_KEY",
        "model_env": "DEEPSEEK_MODEL",
        "default_model": "deepseek-chat",
    },
    "grok": {
        "base_url": "https://api.x.ai/v1",
        "api_key_env": "GROK_API_KEY",
        "model_env": "GROK_MODEL",
        "default_model": "grok-beta",
    },
    "atlascloud": {
        "base_url_env": "ATLASCLOUD_BASE_URL",
        "base_url": "https://api.atlascloud.ai/v1",
        "api_key_env": "ATLASCLOUD_API_KEY",
        "model_env": "ATLASCLOUD_MODEL",
        "default_model": "openai/gpt-4o",
    },
    "minimax": {
        "base_url_env": "MINIMAX_BASE_URL",
        "base_url": "https://api.minimax.io/v1",
        "api_key_env": "MINIMAX_API_KEY",
        "model_env": "MINIMAX_MODEL",
        "default_model": "MiniMax-M2.7",
    },
    "custom": {
        "base_url_env": "CUSTOM_API_URL",
        "base_url": "",
        "api_key_env": "CUSTOM_API_KEY",
        "model_env": "CUSTOM_MODEL",
        "default_model": "",
    },
    "ollama": {
        "base_url_env": "OLLAMA_BASE_URL",
        "base_url": "http://127.0.0.1:11434/v1",
        "api_key_env": "OLLAMA_API_KEY",
        "model_env": "OLLAMA_MODEL",
        "default_model": "llama3.2",
    },
    "local": {
        "base_url_env": "LOCAL_BASE_URL",
        "base_url": "http://127.0.0.1:8080/v1",
        "api_key_env": "LOCAL_API_KEY",
        "model_env": "LOCAL_MODEL",
        "default_model": "unsloth/GLM-4.6V-Flash-GGUF:Q8_0",
    },
}


def get_provider_config(provider_name: Optional[str] = None) -> ProviderConfig:
    """
    Resolve a provider configuration from environment variables.

    Args:
        provider_name: Override. If None, reads LLM_PROVIDER from env.

    Returns:
        Fully resolved ProviderConfig with model, base_url, api_key.
    """
    provider = (provider_name or os.environ.get("LLM_PROVIDER", "local")).lower()
    spec = PROVIDER_REGISTRY.get(provider)

    if not spec:
        # Fallback: use as custom provider with env var overrides
        provider = "custom"
        spec = PROVIDER_REGISTRY["custom"]

    # Resolve API key
    api_key_env = spec.get("api_key_env", "")
    api_key = os.environ.get(api_key_env, "") if api_key_env else ""

    # Resolve base URL
    base_url_env = spec.get("base_url_env")
    if base_url_env:
        base_url = os.environ.get(base_url_env, spec["base_url"])
    else:
        base_url = spec["base_url"]
    # Allow global override
    base_url = os.environ.get("LLM_PROXY_URL", base_url)

    # Resolve model
    model_env = spec.get("model_env", "")
    default_model = spec.get("default_model", "")
    model = os.environ.get(model_env, default_model) if model_env else default_model
    # Allow dedicated code-gen model override
    model = os.environ.get("AI_CODE_GEN_MODEL", model)

    return ProviderConfig(
        provider=provider,
        model=model,
        base_url=base_url,
        api_key=api_key,
    )


def list_providers() -> str:
    """Return a formatted list of available providers."""
    lines = ["Available providers:", ""]
    for name in sorted(PROVIDER_REGISTRY.keys()):
        spec = PROVIDER_REGISTRY[name]
        default = spec.get("default_model", "auto")
        lines.append(f"  {name:12s} → {default}")
    lines.append("")
    lines.append("Set LLM_PROVIDER=<name> in environment or .env file.")
    return "\n".join(lines)