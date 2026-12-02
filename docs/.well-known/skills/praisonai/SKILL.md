---
name: praisonai
description: Build, run, debug, and deploy AI agents, multi-agent teams, YAML workflows, tools, RAG, memory, and offline local models using the PraisonAI Python/TypeScript/Rust SDK and CLI. Use when writing code with praisonaiagents or praisonai, authoring agents.yaml workflows, configuring local models (Ollama/LM Studio/vLLM/MLX), or connecting MCP servers.
---

# PraisonAI SDK & CLI

Use this skill when building or maintaining PraisonAI agents, workflows, tools, or CLI integrations.

## Package Selection

| Need | Install | Import |
|---|---|---|
| Lightweight core Python SDK | `pip install praisonaiagents` | `from praisonaiagents import Agent, Task, AgentTeam, AgentFlow, MCP` |
| Full CLI, bots, serve, dashboard | `pip install praisonai` | `praisonai ...` CLI |
| Standalone MCP server host | `pip install praisonai-mcp` (or `uvx --from praisonai-mcp praisonai-mcp ...`) | `praisonai_mcp` |
| TypeScript / JavaScript SDK | `npm install praisonai` | `import { Agent } from "praisonai"` |
| Rust SDK | `cargo add praisonai` | `use praisonai::Agent;` |

## Minimal Agent Patterns

### Single Agent with a Tool

```python
from praisonaiagents import Agent

def get_weather(city: str) -> str:
    """Return the current weather for a city."""
    return f"Sunny in {city}"

agent = Agent(
    instructions="You are a concise assistant.",
    tools=[get_weather],
)
result = agent.start("What is the weather in London?")
```

### Multi-Agent Team

```python
from praisonaiagents import Agent, Task, AgentTeam

researcher = Agent(name="Researcher", role="Researcher", instructions="Gather key facts.")
writer = Agent(name="Writer", role="Writer", instructions="Write a clear summary.")

team = AgentTeam(
    agents=[researcher, writer],
    tasks=[
        Task(description="Research local LLM runtimes.", agent=researcher),
        Task(description="Summarize findings in 5 bullets.", agent=writer),
    ],
)
team.start()
```

### Declarative YAML Workflow

```bash
praisonai run agents.yaml
```

### Offline / Local Models

```python
from praisonaiagents import Agent

agent = Agent(
    llm="ollama/llama3.2",
    instructions="Answer concisely.",
)
agent.start("Summarize this text offline.")
```

## Key Guidelines

1. **Prefer `praisonaiagents` for library code** — it has minimal dependencies and fast import time.
2. **Use typed functions with docstrings for tools** — PraisonAI auto-generates JSON schemas from Python type hints and docstrings.
3. **Use `MCP(...)` to attach external MCP servers** to any `Agent(tools=MCP(...))`.
4. **Use `praisonai connect <client>`** to register PraisonAI as an MCP server inside Claude Code, Cursor, Codex, VS Code, Antigravity, Gemini CLI, Windsurf, or ChatGPT.
5. **Consult full docs** via `https://praison.ai/docs/llms.txt` or `https://praison.ai/docs/features/add-to-your-agent/`.
