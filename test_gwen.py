"""Quick test of Gwen agent using Phi-4-mini via Ollama."""
import asyncio
import os
import sys

async def test_gwen():
    sys.path.insert(0, ".")

    # Use CLI's provider resolution, then build the agent with correct params
    from gwen_agent.providers import get_provider_config
    from gwen_agent.agent import GwenAgent

    # Resolve ollama provider config
    cfg = get_provider_config("ollama")

    model = "phi4-mini:latest"
    base_url = cfg.base_url  # http://127.0.0.1:11434/v1

    generation_params = {
        "temperature": 0.1,
        "max_tokens": 200,
    }

    agent = GwenAgent(
        model=model,
        base_url=base_url,
        generation_params=generation_params,
        context_window=8192,
        suppress_logs=True,
    )

    print(f"Gwen agent created. Model: {agent.model}")
    print(f"Base URL: {agent.base_url}")
    print(f"Tools: {[t.name for t in agent._tools]}")
    print("\n--- Sending test prompt ---\n")

    try:
        response = await agent.ask("Say 'Hello! Gwen is running!' in exactly 5 words.")
        print(f"Response: {response}")
        print("\n--- Test completed successfully ---")
        return True
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return False

if __name__ == "__main__":
    success = asyncio.run(test_gwen())
    sys.exit(0 if success else 1)
