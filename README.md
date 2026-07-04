# 🕸️ Gwen — Fury-Powered AI Agent Harness

**Gwen** is a full-featured AI agent harness built on top of the [Fury](https://github.com/huwprosser/fury) AI agent library. She's sharp, playful, deeply competent, and comes with filesystem tools, memory management, history auto-compaction, and a distinctive personality.

> _"I don't just help — I elevate."_

## Features

- **🧠 Powered by Fury** — Uses Fury's `Agent`, `Runner`, `HistoryManager` with auto-compaction
- **🛠️ Filesystem Tools** — `read`, `write`, `edit`, `bash` — surgical code assistance
- **🎭 Distinct Personality** — Gwen has a defined character, voice, and rules of engagement
- **📝 Memory System** — `SOUL.md` (identity) + `MEMORY.md` (persistent long-term memory)
- **⚡ Streaming Responses** — Real-time token-by-token streaming with reasoning display
- **🔄 History Compaction** — Automatically summarizes old conversations to save context
- **🔧 Configuration** — Flexible model, API, and generation parameter configuration
- **🏗️ Harness Dashboard Compatible** — Plugs into the existing Gwen dashboard infrastructure

## Quick Start

### Installation

From the `gwen/` directory:

```bash
uv sync
# or with pip:
pip install -e .
```

### Usage

CLI mode (interactive chat):

```bash
gwen --model unsloth/GLM-4.6V-Flash-GGUF:Q8_0
```

With custom server:

```bash
gwen --model my-model --base-url http://localhost:8000/v1
```

```bash
gwen --model my-model --no-reasoning --temperature 0.1
```

## Programmatic Usage

```python
from gwen_agent import GwenAgent

agent = GwenAgent(
    model="unsloth/GLM-4.6V-Flash-GGUF:Q8_0",
    base_url="http://127.0.0.1:8080/v1",
)

# Stream response
async for event in agent.chat("Write a Python script to sort files by date"):
    if event["type"] == "content":
        print(event["text"], end="", flush=True)
    elif event["type"] == "tool_ui":
        print(f"\n[Tool: {event['data'].title}]")
    elif event["type"] == "reasoning":
        print(f"\n[Thinking: {event['text']}]")

# Or just get the full text
response = await agent.ask("What's the weather like?")
print(response)
```

## Configuration

| Argument | Default | Description |
|----------|---------|-------------|
| `--model` | `unsloth/GLM-4.6V-Flash-GGUF:Q8_0` | Model name |
| `--base-url` | `http://127.0.0.1:8080/v1` | OpenAI-compatible API URL |
| `--api-key` | `""` | API key if required |
| `--no-reasoning` | `False` | Disable reasoning stream |
| `--no-memory` | `False` | Skip SOUL.md/MEMORY.md loading |
| `--context-window` | `8192` | Token limit for history compaction |
| `--temperature` | `0.2` | Generation temperature |
| `--max-tokens` | `512` | Max tokens per response |
| `--suppress-logs` | `False` | Suppress Fury startup logs |

## Commands (Interactive Mode)

| Command | Description |
|---------|-------------|
| `/help` | Show help |
| `/quit`, `/exit` | Exit |
| `/clear` | Clear conversation history |
| `/memory` | Show saved MEMORY.md |
| `/remember <text>` | Save a note to memory |

## Project Structure

```
gwen/
├── gwen_agent/              # Main package
│   ├── __init__.py          # Public API exports
│   ├── __main__.py          # `python -m gwen_agent` entry point
│   ├── agent.py             # GwenAgent — Fury wrapper
│   ├── cli.py               # CLI argument parsing and entry point
│   ├── memory.py            # SOUL.md / MEMORY.md management
│   ├── personality.py       # Gwen's system prompt builder
│   ├── tools.py             # Filesystem tool definitions
│   ├── SOUL.md              # Gwen's identity document (loaded at startup)
│   └── MEMORY.md            # Persistent memory file (auto-created)
├── pyproject.toml           # Package configuration
├── README.md                # This file
├── app.py                   # Existing dashboard app
├── config.py                # Dashboard configuration
├── services.py              # Service layer
├── channel monitor.py       # Channel monitoring service
├── healthchecker.py         # Health checking service
├── session manager.py       # Session management service
├── harness_dashboard/       # Dashboard web interface
└── logs/                    # Log directory
```

## Dependencies

- [fury-sdk](https://github.com/huwprosser/fury) — The AI agent library
- `termcolor` — Colored terminal output
- `pydantic` — Tool input schema validation
- `pydantic` — Input/output schema modeling

## License

MIT — see [LICENSE](LICENSE).