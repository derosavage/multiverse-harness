"""CLI entry point for Gwen — invoked via `python -m gwen_agent` or `gwen`."""

import argparse
import asyncio
import sys

from .agent import GwenAgent


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="🕸️  Gwen — A Fury-powered AI agent harness",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  gwen --model unsloth/GLM-4.6V-Flash-GGUF:Q8_0\n"
            "  gwen --model my-model --base-url http://localhost:8000/v1 --no-reasoning\n"
            "  gwen --model my-model --no-memory\n"
        ),
    )

    parser.add_argument(
        "--model",
        type=str,
        default="unsloth/GLM-4.6V-Flash-GGUF:Q8_0",
        help="Model name to use (default: unsloth/GLM-4.6V-Flash-GGUF:Q8_0)",
    )

    parser.add_argument(
        "--base-url",
        type=str,
        default="http://127.0.0.1:8080/v1",
        help="OpenAI-compatible API base URL (default: http://127.0.0.1:8080/v1)",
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
        "--suppress-logs",
        action="store_true",
        help="Suppress Fury startup logs",
    )

    return parser.parse_args()


def main() -> None:
    """Main entry point for the Gwen CLI."""
    args = parse_args()

    generation_params = {
        "temperature": args.temperature,
        "max_tokens": args.max_tokens,
    }

    agent = GwenAgent(
        model=args.model,
        base_url=args.base_url,
        api_key=args.api_key,
        generation_params=generation_params,
        context_window=args.context_window,
        suppress_logs=args.suppress_logs,
        no_memory=args.no_memory,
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