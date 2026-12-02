---
name: praisonai-orchestrator
description: Delegate multi-agent tasks, YAML workflows, RAG knowledge queries, guardrail checks, and web searches to PraisonAI via MCP (praisonai-mcp). Use when a task benefits from structured multi-agent orchestration, reusable YAML pipelines, or PraisonAI knowledge/guardrail tools inside Claude Code, Cursor, Codex, or another MCP client.
---

# PraisonAI Orchestrator (MCP)

Connect the `praisonai` MCP server (`praisonai-mcp`) with a focused, low-token set of six tools so your coding agent can delegate specialized work without bloating context.

## Connect the MCP Server

```bash
# Auto-configure your client (supports claude-code, cursor, codex, vscode, antigravity, gemini-cli, chatgpt, ...)
praisonai connect claude-code --tools praisonai.agent.run,praisonai.workflow.run,praisonai.workflow.run_file,praisonai.rag.query,praisonai.guardrails.check,praisonai.search

# Or run directly via uvx (stdio)
uvx --from praisonai-mcp praisonai-mcp serve --transport stdio \
  --tools praisonai.agent.run,praisonai.workflow.run,praisonai.workflow.run_file,praisonai.rag.query,praisonai.guardrails.check,praisonai.search
```

## When to Use Each Tool

| Tool | Use when |
|---|---|
| `praisonai.agent.run` | Delegating a focused subtask to a PraisonAI assistant |
| `praisonai.workflow.run` | Running an inline YAML multi-agent workflow (sequential, parallel, route, or loop) |
| `praisonai.workflow.run_file` | Executing an existing PraisonAI YAML workflow file from disk |
| `praisonai.rag.query` | Querying a configured PraisonAI RAG knowledge base |
| `praisonai.guardrails.check` | Validating text or agent output against a PraisonAI guardrail policy |
| `praisonai.search` | Running a quick web search via PraisonAI's search tool |

## Best Practices

1. Prefer `praisonai.workflow.run_file` when the workspace already contains a PraisonAI YAML workflow (`agents.yaml` / `workflow.yaml`).
2. Keep inline workflows in `praisonai.workflow.run` concise and deterministic.
3. Ensure an LLM provider API key (e.g. `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or `GEMINI_API_KEY`) or a local Ollama endpoint is configured for model-backed tools.
4. To expose a project's custom agents as dedicated MCP tools, run `praisonai-mcp serve --transport stdio --agents agents.yaml`.
