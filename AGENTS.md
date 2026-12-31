# PraisonAI Documentation Agent Instructions

> **Section renumbering (2026-06):** Former §1.5–§1.9 are now §1.6–§1.10. Grep old issue references against git history if a link looks stale.

This file contains the exact instructions, principles, and patterns for AI agents to create documentation pages for PraisonAI. Follow these instructions precisely to produce consistent, high-quality documentation.

--- 

## 1. Documentation Creation Process

### 1.1 Pre-Creation Checklist

Before creating any documentation page:

1. **Read the SDK source code** - Always read the actual implementation file first
2. **Identify all configuration options** - Extract every parameter, type, and default value
3. **Find the dataclass/config class** - Look in `praisonaiagents/config/feature_configs.py`
4. **Check for related existing docs** - Avoid duplication, ensure consistency
5. **Verify imports** - Confirm exact import paths from the SDK
6. The files you create are **not SDK-focused**; they are **user-focused**. The auto-generated SDK reference covers detailed API surface — these pages must be friendly to non-developers and beginners.
7. **Progressive disclosure** of features.
8. After reading the code, the user should feel *"is it this easy to use?"* — minimal lines, maximum payoff.
9. **Agent-centric**: the top of every document must start with an Agent-centric code example. Features exist, but the angle must always be "how do I do this from the Agent's perspective?".
10. **Include a user-interaction flow** — show how users will actually interact with the feature in a real scenario.

### 1.2 SDK-First Documentation Cycle

```
CRITICAL: Follow this cycle for EVERY documentation page:

┌─────────────────────────────────────────────────────────────┐
│  1. READ SDK SOURCE → 2. UNDERSTAND → 3. DOCUMENT → REPEAT  │
└─────────────────────────────────────────────────────────────┘

For each feature/page:
  1. READ:   Open and read the actual SDK source file
  2. UNDERSTAND: Comprehend the implementation, APIs, and behavior
  3. DOCUMENT: Write/update documentation based on SDK truth
  4. REPEAT: Move to next feature and restart the cycle

NEVER batch-update multiple pages without reading source for each.
ALWAYS verify against source code before making any documentation change.
```

### 1.3 SDK Source Verification

```
Documentation MUST reflect SDK ground truth.

1. Read the SDK file completely
2. Extract ALL parameters with their:
   - Name
   - Type
   - Default value
   - Description (from docstring or code comments)
3. Never guess or assume - if unsure, read more code
4. Never document features that don't exist in SDK
```

### 1.4 File Locations

| Content Type | SDK Location | Docs Location |
|--------------|--------------|---------------|
| Feature configs | `praisonaiagents/config/feature_configs.py` | `docs/features/*.mdx` |
| Agent class | `praisonaiagents/agent/agent.py` | `docs/features/` (new pages) or `docs/concepts/agents.mdx` (existing, human-only) |
| MCP integration | `praisonaiagents/mcp/mcp.py` | `docs/features/` (new pages) or `docs/concepts/mcp.mdx` (existing, human-only) |
| Skills | `praisonaiagents/skills/` | `docs/features/` (new pages) or `docs/concepts/skills.mdx` (existing, human-only) |
| Memory | `praisonaiagents/memory/` | `docs/features/` (new pages) or `docs/concepts/memory.mdx` (existing, human-only) |
| Knowledge | `praisonaiagents/knowledge/` | `docs/features/` (new pages) or `docs/concepts/knowledge.mdx` (existing, human-only) |
| Terminal CLI | `praisonai_code/cli/`, `praisonai_code/runtime/` | `docs/cli/`, `docs/features/` |
| Bots / gateway | `praisonai_bot/bots/`, `praisonai_bot/gateway/` | `docs/features/`, `docs/gateway.mdx` |

> [!CAUTION]
> **AI agents: always write new pages to `docs/features/`** — the `docs/concepts/*.mdx` paths listed above are existing human-approved pages (read-only for AI). See §1.9 (Folder Placement Rules) for the full rules.


In **PraisonAIDocs**, synced Python source is at **repo root** (not `src/`): `praisonaiagents/`, `praisonai/`, `praisonai_code/`, `praisonai_bot/`, and `examples/`.

**Reference folders (check these for any doc proposal, edit, or new page):** the four packages above. Synced daily via `update_repos.sh` / `.github/workflows/update-repos.yml`. Reject or correct proposals that conflict with code there. For bot, gateway, or terminal CLI behaviour, read `praisonai_bot/` and `praisonai_code/` first — `praisonai.bots` / `praisonai.gateway` may be shims. TypeScript and Rust paths below are submodule-only.

> [!IMPORTANT]
> **§1.4 vs §1.9 Precedence:** The "Docs Location" column above describes the **current canonical location** of existing pages — it is not a directive to create new pages in `docs/concepts/`. For **new** feature pages, always default to `docs/features/` (per §1.9). For **edits to existing** `docs/concepts/` pages, explicit per-file human approval is required before any AI agent may make changes (per §1.9). AI agents following the SDK-First Documentation Cycle (§1.2) that encounter a `docs/concepts/` mapping in this table should document the feature in `docs/features/` instead, unless a human has explicitly approved edits to the specific concept page.

### 1.5 Multi-SDK Reference

PraisonAI has three SDK implementations. Use these paths as source of truth:

> **Path note:** Python tiers synced at repo root: `praisonaiagents/` (core SDK), `praisonai/` (wrapper), `praisonai_code/` (terminal CLI), `praisonai_bot/` (bots/gateway). TypeScript and Rust upstream paths below live in the `praisonai-package` submodule and are **not** copied by the daily sync — auto-generation scripts only.

| SDK | Source Code Path | Documentation Path | Parity Tracker |
|-----|------------------|-------------------|----------------|
| **Python (core)** | `praisonaiagents/` | `docs/features/`, `docs/concepts/` (human-only) | `docs/features/DOCS_PARITY.md` |
| **Python (CLI / bot)** | `praisonai_code/`, `praisonai_bot/`, `praisonai/` | `docs/cli/`, `docs/features/`, `docs/gateway.mdx` | `docs/features/DOCS_PARITY.md` |
| **TypeScript/JS** | `praisonai-package/src/praisonai-ts/src/` (submodule only) | `docs/js/` | `docs/js/DOCS_PARITY.md` |
| **Rust** | `praisonai-package/src/praisonai-rust/src/` (submodule only) | `docs/rust/` | `docs/rust/DOCS_PARITY.md` |

> [!NOTE]
> **Two parity trackers, two questions.** PraisonAI uses two distinct parity systems — do not conflate them.
>
> - **`DOCS_PARITY.md`** (this repo, one per SDK) answers: *"Does documentation exist for each SDK feature category?"* Labels: `✅ Documented`, `⚠️ Stub`, `❌ Undocumented`.
> - **`PARITY.md`** (main PraisonAI repo, one per non-Python SDK) answers: *"Does a matching exported symbol name exist in this SDK for each Python export?"* Labels: `✅ exported`, `⏳ missing`.
>
> `PARITY.md` counts exported symbol **names**, not behaviour. An `✅ exported` cell means the name is present in the SDK's public surface — it does **not** verify the capability is reachable, wired up, or behaves like its Python counterpart. Counts include barrel re-exports, so raw totals are not directly comparable across SDKs. For capabilities with a testable contract, rely on their conformance suite rather than the `PARITY.md` table.

**Documentation Parity Trackers** (`DOCS_PARITY.md`) measure **docs-vs-code** — whether each SDK feature category has a documentation page. They are distinct from the main-repo `PARITY.md` trackers, which measure **code-vs-code** (exported symbol-name presence, not behaviour — see the note above). `DOCS_PARITY.md` labels:
- ✅ Documented categories (real content)
- ⚠️ Stub documentation (< 50 lines, needs content)
- ❌ Undocumented categories (needs documentation)

### 1.6 TypeScript SDK Structure

```
praisonai-ts/src/
├── agents/           # Agent implementations
├── tools/            # Tool definitions
├── memory/           # Memory implementations  
├── mcp/              # MCP protocol support
├── observability/    # Tracing integrations
└── index.ts          # Main exports
```

### 1.7 Rust SDK Structure

```
praisonai-rust/src/
├── agent/            # Agent and config
├── llm/              # LLM provider
├── tools/            # Tool system
├── memory/           # Memory stores
├── mcp/              # MCP client
└── lib.rs            # Main exports
```

### 1.8 Auto-Managed Documentation Sections

> [!WARNING]
> **DO NOT manually edit** the following sections in `docs.json`:
> - TypeScript/JS "Features" group entries at `docs/js/`
> - Rust "Features" group entries at `docs/rust/`
> 
> These pages are auto-generated and managed by the parity system.

**To update documentation parity:**
```bash
cd praisonai-package
python3 src/praisonai/scripts/generate_docs_parity.py --copy-docs
```

**Full command for agents (run from repo root):**
```bash
python3 praisonai-package/src/praisonai/scripts/generate_docs_parity.py --copy-docs
```

This command:
1. Scans SDK features and docs for all three SDKs
2. Generates `DOCS_PARITY.md` reports
3. Copies reports to `docs/features/`, `docs/js/`, `docs/rust/`

### 1.9 Folder Placement Rules

> [!CAUTION]
> **AI agents MUST follow these rules strictly. Violations will cause PRs to be rejected.**

| Folder | Who Can Write | Purpose |
|--------|--------------|---------|
| `docs/concepts/` | **HUMAN ONLY** — requires explicit human approval | Core architecture concepts (agents, tasks, workflows) |
| `docs/features/` | **AI agents + humans** | Feature documentation, guides, integrations |
| `docs/tools/` | AI agents + humans | Tool-specific documentation |
| `docs/guides/` | AI agents + humans | How-to guides and tutorials |
| `docs/js/`, `docs/rust/` | **Auto-generated ONLY** | Managed by parity system — do not edit manually |

```
CRITICAL RULES FOR AI AGENTS:

1. NEVER create or modify files in docs/concepts/ — this folder is HUMAN-APPROVED ONLY
2. Place ALL new documentation pages in docs/features/ by default (or docs/tools/, docs/guides/, docs/cli/, docs/deploy/, docs/mcp/ when matching an existing folder)
3. Prefer updating an existing parent feature page over creating single-PR bugfix micro-pages
4. Update docs/docs.json to place new pages in the matching domain tab & subgroup (`Features`, `Agents & Models`, `Plugins`, `CLI & Code`, `UI & Apps`, `Gateway & Bots`, `Deploy & API`, `Recipes & Examples`), NEVER under `Core Concepts` and NEVER dumping unrelated pages into a catch-all group
5. If an issue mentions "concepts", still place the file in docs/features/
6. Do NOT modify existing docs/concepts/ pages without explicit human instruction
7. When reviewing PRs: flag any files in docs/concepts/ as violations
8. Always use root-relative internal links WITHOUT the `/docs/` prefix (e.g., `/features/memory`, `/sdk/reference/...`) — never `/docs/...`
```

### 1.10 AI Agent Behavioral Rules

```
MANDATORY for all AI agents working on this repository:

1. ALWAYS read AGENTS.md before starting work
2. ALWAYS read the SDK source code before documenting a feature
3. NEVER guess API signatures — read the actual code
4. NEVER create placeholder content or stub pages
5. NEVER modify docs.json "Concepts" group entries
6. ALWAYS create a feature branch (never commit to main)
7. ALWAYS create a PR with `gh pr create`
8. ALWAYS verify docs.json is valid JSON after modifications
9. ALWAYS use Mintlify components (Steps, AccordionGroup, CardGroup)
10. ALWAYS include a hero Mermaid diagram with the standard color scheme
```

---

## 2. Page Structure Template

Every concept page MUST follow this exact structure:

```mdx
---
title: "Feature Name"
sidebarTitle: "Feature Name"
description: "One-line description of what this feature does"
icon: "icon-name"
---

{/* One sentence explaining the feature - what it does, not how */}

{/* Hero Mermaid diagram showing the concept visually */}

## Quick Start

<Steps>
<Step title="Simple Usage">
{/* Minimal code example - enable with True */}
</Step>

<Step title="With Configuration">
{/* Code example with config class */}
</Step>
</Steps>

---

## How It Works

{/* Sequence diagram or flow diagram */}

{/* Brief explanation table */}

---

## Configuration Options

{/* Link to auto-generated SDK reference - DO NOT duplicate SDK parameters here */}
{/* TypeScript: /sdk/reference/typescript/{classes,modules,functions}/ */}
{/* Rust: /sdk/reference/rust/{classes,modules,functions}/ */}

<Card title="[Feature] API Reference" icon="code" href="/sdk/reference/typescript/classes/[FeatureConfig]">
  TypeScript configuration options
</Card>
<Card title="[Feature] Rust Reference" icon="code" href="/sdk/reference/rust/classes/[FeatureConfig]">
  Rust configuration options
</Card>

---

## Common Patterns

{/* 2-3 practical usage patterns */}

---

## Best Practices

<AccordionGroup>
{/* 3-4 best practices as accordions */}
</AccordionGroup>

---

## Related

<CardGroup cols={2}>
{/* 2 related concept pages */}
</CardGroup>
```

---

## 3. Mermaid Diagram Standards

### 3.1 Color Scheme

Use this EXACT color scheme for consistency:

```
Primary Colors:
- #8B0000 (Dark Red)    - Agents, inputs, outputs, tasks
- #189AB4 (Teal/Cyan)   - Tools, processes, middleware
- #10B981 (Green)       - Success, results, completion
- #F59E0B (Amber)       - Warnings, planners, intermediate steps
- #6366F1 (Indigo)      - Configuration, settings, options

Text:
- #fff (White)          - Always use white text for contrast
- #7C90A0              - Stroke color for borders
```

### 3.2 Diagram Types by Use Case

| Use Case | Diagram Type | Example |
|----------|--------------|---------|
| Feature overview | `graph LR` | Show flow left-to-right |
| Process flow | `graph TB` | Show steps top-to-bottom |
| Interactions | `sequenceDiagram` | Show agent-user-system interactions |
| Options/modes | `graph TB` with subgraphs | Show different configurations |

### 3.3 Hero Diagram Template

Every page starts with a hero diagram:

```mermaid
graph LR
    subgraph "Feature Name"
        A[📋 Input] --> B[🧠 Process]
        B --> C[✅ Output]
    end
    
    classDef input fill:#6366F1,stroke:#7C90A0,color:#fff
    classDef process fill:#F59E0B,stroke:#7C90A0,color:#fff
    classDef output fill:#10B981,stroke:#7C90A0,color:#fff
    
    class A input
    class B process
    class C output
```

### 3.4 Sequence Diagram Template

For showing interactions:

```mermaid
sequenceDiagram
    participant User
    participant Agent
    participant Feature
    
    User->>Agent: Request
    Agent->>Feature: Process
    Feature-->>Agent: Result
    Agent-->>User: Response
```

---

## 4. Mintlify Components Usage

### 4.1 Required Components

Every page MUST use:

| Component | Purpose | When to Use |
|-----------|---------|-------------|
| `<Steps>` | Quick start | Always in Quick Start section |
| `<AccordionGroup>` | Best practices | Always in Best Practices section |
| `<CardGroup>` | Related pages | Always in Related section |

### 4.2 Component Syntax

**Steps:** Wrap content in `<Steps>` with `<Step title="...">` children.

**AccordionGroup:** Wrap in `<AccordionGroup>` with `<Accordion title="...">` children.

**CardGroup:** Use `<CardGroup cols={2}>` with `<Card title="..." icon="..." href="...">` children.

**Tabs:** Wrap in `<Tabs>` with `<Tab title="...">` children containing code blocks.

### 4.3 Callouts

Use `<Note>`, `<Warning>`, `<Tip>`, or `<Info>` tags for callouts.

---

## 5. Code Example Standards

### 5.1 Code Quality Rules

```
EVERY code example MUST:
1. Run without modification (copy-paste success)
2. Include ALL necessary imports
3. Use realistic but simple data
4. Be the SHORTEST way to accomplish the task
5. Show the feature being documented, not unrelated features
6. Compile with the version on npm if it is a TypeScript sample in docs/js/ that imports from 'praisonai'
   (write no-check after the language if it must not compile, or needs a version that is not on npm yet;
   command: docs/js/development.mdx)
```

### 5.2 Import Patterns

Always use these exact imports:

```python
# Single agent
from praisonaiagents import Agent

# With config
from praisonaiagents import Agent, PlanningConfig

# Multi-agent
from praisonaiagents import Agent, Task, PraisonAIAgents

# MCP
from praisonaiagents import Agent
from praisonaiagents.mcp import MCP

# Workflow primitives — use the friendly top-level import
from praisonaiagents import when, parallel, loop
# NOT: from praisonaiagents.workflows import when, parallel, loop

# Terminal CLI / bot (when documenting those tiers — verify path in synced source)
from praisonai_bot.bots import Bot
from praisonai_code.cli.main import main  # example; confirm in praisonai_code/
```

### 5.3 Example Structure

**Quick Start Example (Simple):**
```python
from praisonaiagents import Agent

agent = Agent(
    name="Agent Name",
    instructions="Clear instructions",
    feature=True  # Enable with True
)

agent.start("User request")
```

**Quick Start Example (With Config):**
```python
from praisonaiagents import Agent, FeatureConfig

agent = Agent(
    name="Agent Name",
    instructions="Clear instructions",
    feature=FeatureConfig(
        option1="value",
        option2=True,
    )
)
```

### 5.4 Configuration Table Format

Always document ALL options from the SDK:

```markdown
| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `option_name` | `type` | `default` | What it does |
```

---

## 6. Writing Style

### 6.1 Principles

| Principle | Do | Don't |
|-----------|-----|-------|
| **Concise** | "Planning breaks tasks into steps" | "Planning is a feature that allows agents to break down complex tasks into smaller, more manageable steps" |
| **Active voice** | "Enable planning with `planning=True`" | "Planning can be enabled by setting the planning parameter to True" |
| **Direct** | "Use `gpt-6.2-sol` for planning" | "It is recommended that you consider using gpt-6.2-sol for planning" |
| **Specific** | "Set `timeout=60` for slow servers" | "Increase the timeout if needed" |
Additional style rules:
- All documents should focus on **non-developers**.
- Less descriptive.
- After reading the code, the reader should feel *"is it this easy to use?"*.
- If there are different concepts in one page, explain **each** concept with its own Mermaid diagram.
- Include a flow diagram when it helps the user.
- If a page has multiple options, add a Mermaid **decision diagram** showing which option fits which scenario.
- Use friendly, top-level imports — e.g. `from praisonaiagents import when, parallel, loop`, **not** `from praisonaiagents.workflows import when, parallel, loop`.

### 6.2 Section Introductions

Each section starts with ONE sentence, no more:

```
✅ Good: "Planning enables agents to think before acting."
❌ Bad: "Planning is a powerful feature that enables agents to think before acting. It allows them to break down complex tasks into smaller steps. This is useful for many scenarios."
```

### 6.3 Forbidden Phrases

Never use:
- "In this section, we will..."
- "As you can see..."
- "It's important to note that..."
- "Please note that..."
- "Let's take a look at..."
- "The following example shows..."

Instead, just show the content directly.

---

## 7. Configuration Documentation Pattern

### 7.1 Precedence Ladder Pattern

Features support multiple configuration levels. Document each level based on the feature's supported options:

**Precedence Ladder:** `Instance > Config > Array > Dict > String > Bool > Default`

```python
# Level 1: Bool (simplest)
agent = Agent(feature=True)

# Level 2: String
agent = Agent(feature="option_name")

# Level 3: Dict
agent = Agent(feature={"option": "value", "enabled": True})

# Level 4: Array
agent = Agent(feature=["option1", "option2"])

# Level 5: Config class
agent = Agent(feature=FeatureConfig(option="value"))

# Level 6: Instance (full control)
feature_instance = Feature(option="value")
agent = Agent(feature=feature_instance)
```

Document each level the feature supports - not all features support all levels.

### 7.2 SDK Config Extraction

When reading SDK `feature_configs.py`, extract:

```python
@dataclass
class FeatureConfig:
    option1: str = "default"      # Extract: option1, str, "default"
    option2: bool = False         # Extract: option2, bool, False
    option3: Optional[int] = None # Extract: option3, int, None
```

Convert to documentation table:

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `option1` | `str` | `"default"` | Description from docstring |
| `option2` | `bool` | `False` | Description from docstring |
| `option3` | `int` | `None` | Description from docstring |

---

## 8. Mintlify Frontmatter

### 8.1 Required Fields

```yaml
---
title: "Feature Name"           # Display title
sidebarTitle: "Feature Name"    # Sidebar title (usually same)
description: "One-line desc"    # Meta description
icon: "icon-name"               # Lucide icon name
---
```

### 8.2 Icon Selection

| Feature Type | Icon |
|--------------|------|
| Planning | `list-check` |
| Reflection | `rotate` |
| Skills | `puzzle-piece` |
| Hooks | `webhook` |
| Autonomy | `robot` |
| Output | `display` |
| Execution | `play` |
| Caching | `database` |
| Templates | `file-code` |
| Web | `globe` |
| MCP | `plug` |
| Memory | `brain` |
| Knowledge | `book` |
| Tools | `wrench` |
| Agents | `user` |

---

## 9. Quality Checklist

Before submitting any documentation page, verify:

### 9.1 Structure
- [ ] Frontmatter complete (title, sidebarTitle, description, icon)
- [ ] Hero diagram present
- [ ] Quick Start with Steps component
- [ ] Configuration Options table complete
- [ ] Best Practices with AccordionGroup
- [ ] Related section with CardGroup

### 9.2 SDK Accuracy
- [ ] All config options documented
- [ ] Types match SDK exactly
- [ ] Defaults match SDK exactly
- [ ] Import paths are correct
- [ ] No undocumented features

### 9.3 Code Quality
- [ ] All examples run without modification
- [ ] All imports included
- [ ] Examples are minimal (shortest way)
- [ ] No placeholder values like "your-key-here"
- [ ] `python -I scripts/check_samples.py docs --only features/foo.mdx --source ../PraisonAI --baseline scripts/samples_baseline.json` finds nothing new (page without `docs/`; needs Python 3.12 or newer, `pip install praisonai praisonai-tools` and a checkout of PraisonAI at the tag of that release). After you correct, move or delete a page with known problems, add `--update-baseline` and name the old and the new page after `--only`
- [ ] A block that shows a wrong call on purpose has `{/* check-samples: ignore */}` on the line above it
- [ ] TypeScript samples in `docs/js/` pass `npm run check:docs` (see `docs/js/development.mdx`); only one that is meant not to compile, or that needs a version that is not on npm yet, is marked `no-check`

### 9.4 Diagrams
- [ ] Color scheme matches standard
- [ ] White text on colored backgrounds
- [ ] classDef declarations present
- [ ] Diagram explains the concept visually

### 9.5 Writing
- [ ] One-sentence section intros
- [ ] No forbidden phrases
- [ ] Active voice
- [ ] Concise explanations

---

## 10. Example: Complete Page

Here's a complete example following all standards:

```mdx
---
title: "Caching"
sidebarTitle: "Caching"
description: "Cache LLM responses to reduce costs and latency"
icon: "database"
---

Caching stores LLM responses to avoid redundant API calls, reducing costs and improving response times.

```mermaid
graph LR
    subgraph "Caching Flow"
        Request[📝 Request] --> Check{🔍 Cache?}
        Check -->|Hit| Return[⚡ Return]
        Check -->|Miss| LLM[🤖 LLM]
        LLM --> Store[💾 Store]
        Store --> Return
    end
    
    classDef request fill:#6366F1,stroke:#7C90A0,color:#fff
    classDef cache fill:#F59E0B,stroke:#7C90A0,color:#fff
    classDef result fill:#10B981,stroke:#7C90A0,color:#fff
    
    class Request request
    class Check,Store cache
    class LLM,Return result
```
