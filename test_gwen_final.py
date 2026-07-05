"""Final test: Send a message through Ollama API using Gwen's system prompt."""
import json
import urllib.request
import urllib.error

def test():
    from gwen_agent.personality import build_gwen_prompt
    from gwen_agent.tools import get_gwen_tools
    from gwen_agent.memory import load_context_files

    # Build Gwen's system prompt exactly as the agent does
    cwd = r"c:\Users\Administrator\Desktop\gwen"
    context_files = load_context_files()
    system_prompt = build_gwen_prompt(cwd=cwd, context_files=context_files)
    
    print("=" * 60)
    print("Gwen Test — Direct LLM Call with Gwen's System Prompt")
    print("=" * 60)
    print()
    print(f"✅ System prompt built ({len(system_prompt)} chars)")
    print(f"✅ Tools: {[t.name for t in get_gwen_tools()]}")
    print(f"✅ Context files: {[f[0] for f in context_files]}")
    print()
    
    # Make the API call
    payload = json.dumps({
        "model": "phi4-mini:latest",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": "Introduce yourself in one sentence. Who are you?"}
        ],
        "temperature": 0.2,
        "max_tokens": 100,
        "stream": False,
    }).encode("utf-8")
    
    print("--- Sending to Ollama (phi4-mini) with Gwen's identity ---")
    print()
    
    req = urllib.request.Request(
        "http://127.0.0.1:11434/v1/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        
        print(f"🤖 Gwen says: \"{content}\"")
        print()
        print(f"📊 Tokens: {usage.get('prompt_tokens', '?')} prompt -> {usage.get('completion_tokens', '?')} completion")
        print()
    
    print("✅ TEST PASSED! Gwen is working with phi4-mini via Ollama.")

if __name__ == "__main__":
    test()