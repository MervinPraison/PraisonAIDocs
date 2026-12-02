---
name: praisonai
description: Build, run, and deploy AI agents, multi-agent teams, YAML workflows, tools, RAG, and offline local models with the PraisonAI SDK, CLI, and MCP server.
---

# PraisonAI Agent Capabilities

PraisonAI is a lightweight, production-ready AI agent framework that runs agents in Python, TypeScript/JavaScript, Rust, YAML, and CLI — in the cloud or fully offline on local models.

## Install

```bash
# Python core SDK (lightweight)
pip install praisonaiagents

# Full PraisonAI CLI + integrations
curl -fsSL https://praison.ai/install.sh | bash
# or: pip install praisonai

# Add PraisonAI agent skills to Claude Code, Cursor, Codex, and other agents
npx skills add https://praison.ai/docs

# Add PraisonAI MCP tools to your coding agent (20+ clients)
praisonai connect claude-code   # or: cursor, codex, vscode, antigravity, gemini-cli, chatgpt
```

## Core Primitives (Python)

- **Single Agent:** `from praisonaiagents import Agent; Agent(instructions="...").start("...")`
- **Multi-Agent Team:** `from praisonaiagents import Agent, Task, AgentTeam`
- **Workflows:** `from praisonaiagents import AgentFlow` (sequential, parallel, route, loop)
- **Tools:** Pass any typed Python function (with docstring) in `Agent(tools=[my_fn])`
- **MCP Client:** `from praisonaiagents import Agent, MCP; Agent(tools=MCP("..."))`
- **Offline / Local Models:** `Agent(llm="ollama/llama3.2", instructions="...")` (also LM Studio, llama.cpp, vLLM, MLX)
- **Declarative YAML:** `praisonai run agents.yaml`

## Connect via MCP Server (`praisonai-mcp`)

Start a focused stdio MCP server (6 curated tools, low token overhead):

```bash
uvx --from praisonai-mcp praisonai-mcp serve --transport stdio \
  --tools praisonai.agent.run,praisonai.workflow.run,praisonai.workflow.run_file,praisonai.rag.query,praisonai.guardrails.check,praisonai.search
```

Or expose your own `agents.yaml` as MCP tools:

```bash
praisonai-mcp serve --transport stdio --agents agents.yaml
```

For remote clients (ChatGPT, Claude Connectors, remote editors), run Streamable HTTP with OAuth 2.1:

```bash
praisonai-mcp serve --transport http-stream --host 0.0.0.0 --port 8080 --oauth
```

## Documentation & Discovery Endpoints

- Documentation index: `https://praison.ai/docs/llms.txt`
- Full docs text: `https://praison.ai/docs/llms-full.txt`
- Well-known skills index: `https://praison.ai/docs/.well-known/skills/index.json`
- Add to your agent guide: `https://praison.ai/docs/features/add-to-your-agent/`
