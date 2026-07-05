"""Direct test of Gwen agent via Ollama with longer timeout and simple prompt."""
import asyncio
import sys

async def main():
    from gwen_agent.providers import get_provider_config
    from gwen_agent.agent import GwenAgent

    cfg = get_provider_config("ollama")
    
    agent = GwenAgent(
        model="phi4-mini:latest",
        base_url=cfg.base_url,
        generation_params={"temperature": 0.1, "max_tokens": 50},
        context_window=4096,
        suppress_logs=True,
    )
    
    print(f"✅ Agent created: model={agent.model}")
    print(f"✅ Base URL: {agent.base_url}")
    print(f"✅ Tools: {[t.name for t in agent._tools]}")
    print()
    print("--- Sending: 'Say hello in exactly 3 words' ---")
    print()
    
    try:
        response = await asyncio.wait_for(
            agent.ask("Say hello in exactly 3 words"),
            timeout=120
        )
        print(f"📝 Response: {response}")
        print("✅ TEST PASSED!")
    except asyncio.TimeoutError:
        print("⏱️  Timed out after 120s")
        print("   (The Fury SDK streaming may be slow with this model)")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())