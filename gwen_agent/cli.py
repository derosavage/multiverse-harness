"""CLI entry point for Gwen — invoked via `python -m gwen_agent` or `gwen`."""

import argparse
import asyncio
import os
import sys

from .agent import GwenAgent
from .providers import get_provider_config, list_providers


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Gwen -- A Fury-powered AI agent harness",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  gwen --provider openrouter\n"
            "  gwen --provider ollama\n"
            "  gwen --provider local\n"
            "  gwen --caveman full\n"
            "  gwen --marketplace ~/agents --caveman ultra\n"
        ),
    )

    parser.add_argument(
        "--provider",
        type=str,
        default=None,
        help="LLM provider (openrouter, openai, google, deepseek, grok, atlascloud, minimax, custom, ollama, local). "
             "Overrides LLM_PROVIDER env var. See --list-providers for details.",
    )

    parser.add_argument(
        "--list-providers",
        action="store_true",
        help="Show available providers and exit",
    )

    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="Model name (overrides provider default and AI_CODE_GEN_MODEL)",
    )

    parser.add_argument(
        "--base-url",
        type=str,
        default=None,
        help="OpenAI-compatible API base URL (overrides provider default and LLM_PROXY_URL)",
    )

    parser.add_argument(
        "--api-key",
        type=str,
        default="",
        help="API key if required (default: none)",
    )

    parser.add_argument(
        "--no-reasoning",
        action="store_true",
        help="Disable reasoning stream content",
    )

    parser.add_argument(
        "--no-memory",
        action="store_true",
        help="Disable loading SOUL.md/MEMORY.md context files",
    )

    parser.add_argument(
        "--context-window",
        type=int,
        default=8192,
        help="Target context window size for history compaction (default: 8192)",
    )

    parser.add_argument(
        "--temperature",
        type=float,
        default=0.2,
        help="Generation temperature (default: 0.2)",
    )

    parser.add_argument(
        "--max-tokens",
        type=int,
        default=512,
        help="Maximum tokens per response (default: 512)",
    )

    parser.add_argument(
        "--marketplace",
        type=str,
        default=None,
        help="Path to a clone of wshobson/agents marketplace (or set GWEN_MARKETPLACE env var)",
    )

    parser.add_argument(
        "--list-plugins",
        action="store_true",
        help="List all available marketplace plugins and exit",
    )

    parser.add_argument(
        "--caveman",
        type=str,
        default=None,
        choices=["off", "lite", "full", "ultra", "wenyan"],
        help="Caveman mode level (off/lite/full/ultra/wenyan). Cuts output tokens ~65%%.",
    )

    parser.add_argument(
        "--suppress-logs",
        action="store_true",
        help="Suppress Fury startup logs",
    )

    return parser.parse_args()


def main() -> None:
    """Main entry point for the Gwen CLI."""
    args = parse_args()

    # Handle --list-providers
    if args.list_providers:
        print(list_providers())
        sys.exit(0)

    # Resolve provider config
    if args.provider:
        cfg = get_provider_config(args.provider)
    else:
        cfg = get_provider_config()  # reads LLM_PROVIDER env var

    # CLI flags override provider config
    model = args.model or cfg.model
    base_url = args.base_url or cfg.base_url
    api_key = args.api_key or cfg.api_key
    context_window = args.context_window or cfg.context_window

    generation_params = {
        "temperature": args.temperature,
        "max_tokens": args.max_tokens,
    }

    from .marketplace import MarketplaceManager

    # Handle --list-plugins (no agent needed)
    if args.list_plugins:
        marketplace_path = args.marketplace or os.environ.get("GWEN_MARKETPLACE", "")
        if not marketplace_path:
            print("Error: No marketplace path. Set --marketplace <path> or GWEN_MARKETPLACE env var.")
            sys.exit(1)
        mm = MarketplaceManager(marketplace_root=marketplace_path)
        plugin_dirs = mm.discover()
        print(f"Found {len(plugin_dirs)} plugin(s) in {marketplace_path}:\n")
        for d in plugin_dirs:
            print(f"  {d}")
        sys.exit(0)

    # Activate caveman mode if requested
    from .caveman import activate as caveman_activate, list_levels as caveman_levels
    if args.caveman:
        msg = caveman_activate(args.caveman)
        print(f"  {msg}")

    agent = GwenAgent(
        model=model,
        base_url=base_url,
        api_key=api_key,
        generation_params=generation_params,
        context_window=context_window,
        suppress_logs=args.suppress_logs,
        no_memory=args.no_memory,
        marketplace_path=args.marketplace,
    )

    try:
        asyncio.run(
            agent.interactive_chat(reasoning=not args.no_reasoning)
        )
    except KeyboardInterrupt:
        print("\n\nLater, spider. 🕸️")
        sys.exit(0)


if __name__ == "__main__":
    main()