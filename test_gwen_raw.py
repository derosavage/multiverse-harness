"""Test Gwen using raw Fury Agent directly with a non-streaming call."""
import asyncio
import sys

async def main():
    from gwen_agent.tools import get_gwen_tools
    from fury import Agent

    tools = get_gwen_tools()
    
    agent = Agent(
        model="phi4-mini:latest",
        system_prompt="You are Gwen, a helpful AI assistant. Be concise.",
        tools=tools,
        base_url="http://127.0.0.1:11434/v1",
        generation_params={"temperature": 0.1, "max_tokens": 50},
        suppress_logs=True,
    )
    
    print("✅ Fury Agent created directly")
    print(f"✅ Model: phi4-mini:latest")
    print(f"✅ Tools: {[t.name for t in tools]}")
    print()
    
    # Send a simple message through Fury's chat
    print("--- Sending prompt via Fury Agent ---")
    print()
    
    parts = []
    async for event in agent.chat(
        history=[{"role": "user", "content": "Say hello in exactly 3 words"}],
        reasoning=False,
    ):
        if event.content:
            parts.append(event.content)
            print(f"📝 {event.content}", end="", flush=True)
    
    response = "".join(parts)
    print(f"\n\n✅ Response captured: \"{response}\"")
    print("✅ TEST PASSED!")

if __name__ == "__main__":
    asyncio.run(main())