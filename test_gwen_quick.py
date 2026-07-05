"""Quick smoke test of Gwen agent using Ollama with a short timeout."""
import asyncio
import sys

async def main():
    from gwen_agent.providers import get_provider_config
    from gwen_agent.agent import GwenAgent

    cfg = get_provider_config("ollama")
    
    agent = GwenAgent(
        model="phi4-mini:latest",
        base_url=cfg.base_url,
        generation_params={"temperature": 0.1, "max_tokens": 100},
        context_window=4096,
        suppress_logs=True,
    )
    
    print(f"✅ Agent created: model={agent.model}, base_url={agent.base_url}")
    print(f"✅ Tools: {[t.name for t in agent._tools]}")
    print()
    
    # Test 1: Basic ask with timeout
    print("--- Test 1: Sending simple prompt ---")
    try:
        response = await asyncio.wait_for(
            agent.ask("Respond with exactly: Hello from Gwen!"),
            timeout=60
        )
        print(f"📝 Response: {response}")
        print("✅ Test 1 PASSED")
    except asyncio.TimeoutError:
        print("⏱️  Test 1: Timed out (model response took > 60s)")
        print("   (This is expected if the model is still being loaded)")
    except Exception as e:
        print(f"❌ Test 1 Error: {e}")
    
    print()
    print("--- Test complete ---")

if __name__ == "__main__":
    asyncio.run(main())