# 🐙 Agent Octopus

<p align="center">
  <strong>A unified research CLI connecting <a href="https://github.com/project-cinderblock">Project Cinderblock</a> MCPs, <code>octo-com</code> runbooks, and <a href="https://github.com/octopus-harness/noteking">NoteKing</a> / Jupyter persistence.</strong>
</p>

<p align="center">
  <a href="https://github.com/octopus-harness/agent-octopus/releases"><img src="https://img.shields.io/badge/version-1.0.0-emerald.svg?style=flat-square" alt="Version 1.0.0" /></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.12%2B-3776AB.svg?style=flat-square&logo=python&logoColor=white" alt="Python 3.12+" /></a>
  <a href="https://github.com/pydantic/pydantic-ai"><img src="https://img.shields.io/badge/Pydantic_AI-0.0.49%2B-e92063.svg?style=flat-square&logo=pydantic&logoColor=white" alt="Pydantic AI" /></a>
  <a href="https://modelcontextprotocol.io/"><img src="https://img.shields.io/badge/MCP-1.3%2B-purple.svg?style=flat-square" alt="MCP" /></a>
  <a href="https://github.com/project-cinderblock"><img src="https://img.shields.io/badge/Knowledge-Project_Cinderblock-6366f1.svg?style=flat-square" alt="Project Cinderblock" /></a>
  <a href="https://github.com/octopus-harness/noteking"><img src="https://img.shields.io/badge/Notes-NoteKing-10b981.svg?style=flat-square" alt="NoteKing" /></a>
  <a href="https://github.com/octopus-harness/octo-com"><img src="https://img.shields.io/badge/Runbooks-octo--com-d946ef.svg?style=flat-square" alt="octo-com" /></a>
  <a href="https://pydantic.dev/logfire"><img src="https://img.shields.io/badge/Observability-Logfire-FF5722.svg?style=flat-square" alt="Logfire" /></a>
  <a href="https://github.com/octopus-harness/octopus"><img src="https://img.shields.io/badge/Ecosystem-Octopus_Harness-d946ef.svg?style=flat-square" alt="Octopus Harness" /></a>
  <a href="https://opensource.org/licenses/MIT"><img src="https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square" alt="License: MIT" /></a>
</p>

---

Agent Octopus is a multi-agent research CLI built on **[Pydantic AI](https://github.com/pydantic/pydantic-ai)**, the **[Model Context Protocol (MCP)](https://modelcontextprotocol.io/)**, and the **[`octo-com` (`com`)](https://github.com/octopus-harness/octo-com)** runbook framework.

It turns **[Project Cinderblock](https://github.com/project-cinderblock)** domain MCP servers into a consistent, keyboard-driven research interface:

1. **Select a domain specialist** at startup (mythology, astronomy, biology, chemistry, physics, or geopolitics).
2. **Extract knowledge** using versioned `octo-com` (`$$`) prompt runbooks scoped to that domain, plus interactive next-step actions.
3. **Move down the research chain** in one keystroke: polish prose with **Memorable** (`Ctrl+E`), save structured notes to **[NoteKing](https://github.com/octopus-harness/noteking)** (`Ctrl+S`), or export findings into a **Jupyter notebook** (`Ctrl+Y`).

```
+------------------------------------------------------------------------------------------------------+
|                                     STARTUP SPECIALIST SELECTOR                                      |
|  - Pick a Cinderblock domain specialist interactively (or pass --specialist <name>)                  |
|  - Scopes $$ command autocomplete and numbered selection to that specialist's octo-com category      |
+------------------------------------------------------------------------------------------------------+
                                                   |
                                                   v
+------------------------------------------------------------------------------------------------------+
|                              CINDERBLOCK RESEARCH SPECIALIST (Pydantic AI)                           |
|  mythologist | astronomer | biologist | chemist | physicist | statesman                              |
|  - Boots only its domain MCP server on demand via AsyncExitStack                                     |
|  - Executes $$<domain>_find runbooks, counterparts, clustering, snapshots, & synthesis reports       |
|  - Surfaces "Recommended Next Steps & Actions" navigable via Up/Down arrows or index numbers         |
+------------------------------------------------------------------------------------------------------+
                                                   |
                   +-------------------------------+-------------------------------+
                   |                               |                               |
                   v                               v                               v
+-----------------------------------+ +-------------------------+ +------------------------------------+
|        Ctrl+E: READABILITY        | |    Ctrl+S: NOTEKING     | |       Ctrl+Y: JUPYTER NOTEBOOK     |
|        readability specialist     | | save_research_specialist| |    save_to_notebook_specialist     |
|           (memorable)             | |  (memorable, noteking)  | |        (memorable, jupyter)        |
+-----------------------------------+ +-------------------------+ +------------------------------------+
```

---

## ⚡ Core Philosophy & Research Pipeline

1. **Deterministic Specialist Isolation**: Instead of dumping every MCP tool schema into one context window, you choose a single domain specialist per session. Each specialist boots only the MCP server(s) it needs on demand via `AsyncExitStack` (with legacy MCP handshake support in `src/agent_octopus/mcp_loader.py` for Node/Jupyter servers) and tears them down cleanly.
2. **Consistent Prompt Management with `octo-com`**: Research prompts live as version-controlled Markdown runbooks managed by `com` (`octo-com`), with `{{variable}}` interpolation from `~/.config/octo-com/vars.yml`. Autocomplete (`$` or `Tab`) is automatically scoped to the active specialist's category.
3. **Interactive Next-Step Navigation**: Cinderblock specialists conclude entity lookups with a structured **Recommended Next Steps & Actions** list (counterparts, clustering, snapshots, map-reduce reports, deep synthesis). When detected, you can cycle through options with `↑`/`↓` arrows and press `Enter` to prefill the action, or type a number/free-form prompt directly.
4. **One-Keystroke Downstream Persistence**:
   - **`Ctrl+E`** — Runs a manual readability pass via `readability` (`memorable` MCP) to rewrite the latest response in your voice and updates the session ledger.
   - **`Ctrl+S`** — Runs `save_research_specialist` (`memorable` + `noteking` MCPs) using the domain's `<domain>_save_research` (or `add_research`) runbook to save the note into **NoteKing**.
   - **`Ctrl+Y`** — Runs `save_to_notebook_specialist` (`memorable` + `jupyter` MCPs) using `<domain>_save_to_notebook` to persist findings into a **Jupyter notebook**.
   - **`Ctrl+U`** — Starts a new session and returns to the specialist selector.
   - **`Ctrl+Q`** — Exits cleanly.

---

## 🛠️ The `octo-com` (`com`) Framework Integration

`agent-octopus` integrates natively with `com` ([`octo-com`](https://github.com/octopus-harness/octo-com)) so every Cinderblock query, readability pass, NoteKing save, and Jupyter export is driven by a consistent Markdown runbook.

### How `com` Runbooks Work
`com` stores Markdown runbooks in your configured commands directory (`com config set-dir` or `$OCTO_COMMANDS_DIR`). Each `.md` command begins with a 4-line header:

```markdown
Usage: $$god_find `<query>`
Args: `<query>`
Description: Search Syncretica for a deity, myth, or cross-pantheon counterpart.
Category: mythology

Tool use is allowed for this command.

1. Generate relevant spelling variants for `<query>` if needed.
2. Use the `syncretica` MCP to search for matching deity entries and return key attributes.
3. Present structured findings followed by Recommended Next Steps & Actions.
```

Downstream persistence commands follow the same pattern (for example `god_save_research` for `Ctrl+S` and `god_save_to_notebook` for `Ctrl+Y`), using `{{variable}}` templates from `~/.config/octo-com/vars.yml` (such as project IDs or writing-ruleset IDs) so you never hardcode IDs in prompts.

### Essential `com` CLI Commands

| Command | Purpose |
|---|---|
| `com` / `com tui` | Launch the interactive terminal studio for browsing and testing commands |
| `com list [--category <cat>]` | List registered commands with category, arguments, and descriptions |
| `com get <name> [--raw]` | Print interpolated Markdown runbook (`--raw` displays raw `{{variable}}` templates) |
| `com add <name> --category <cat>` | Create a new `.md` runbook with the required 4-line header |
| `com edit <name>` | Open the command definition in your default `$EDITOR` |
| `com rm <name>` | Remove a command definition |
| `com vars [show\|edit]` | View or edit global template variables stored in `~/.config/octo-com/vars.yml` |
| `com config [show\|set-dir]` | Display active directory or configure persistent command root |

---

## 🤖 Built-in Specialists & MCP Ecosystem

Agent Octopus registers **6 user-selectable Cinderblock specialists** and **3 internal pipeline specialists** in [`src/agent_octopus/specialists/__init__.py`](src/agent_octopus/specialists/__init__.py), backed by [`mcp_config.json`](mcp_config.json).

### Cinderblock Research Specialists

| Specialist | `octo-com` Category | MCP Server | Save Runbooks (`Ctrl+S` / `Ctrl+Y`) | Primary Capabilities |
|---|---|---|---|---|
| **`mythologist`** | `mythology` | `syncretica` | `god_save_research` / `god_save_to_notebook` | Comparative mythology, deities, cross-pantheon counterparts, archetype clustering, snapshots, and synthesis reports. |
| **`astronomer`** | `astronomy` | `astronomer` | `astronomer_save_research` / `astronomer_save_to_notebook` | Comparative astrophysics, cosmic structures, star systems, celestial body manifolds, and clustering/synthesis. |
| **`biologist`** | `biology` | `biologist` | `biologist_save_research` / `biologist_save_to_notebook` | Comparative biology, organismal taxonomy, biomes, species manifolds, and evolutionary convergence reports. |
| **`chemist`** | `chemistry` | `chemist` | `chemist_save_research` / `chemist_save_to_notebook` | Comparative chemistry, molecular structures, functional group manifolds, and synthesis monographs. |
| **`physicist`** | `physics` | `physicist` | `physicist_save_research` / `physicist_save_to_notebook` | Comparative particle physics, subatomic particles, quantum state manifolds, and quantum cluster synthesis. |
| **`statesman`** | `geopolitics` | `statesman` | `statesman_save_research` / `statesman_save_to_notebook` | Comparative geopolitics, statecraft, urban power centers, cross-continental catalogs, and cosine distance manifolds. |

### Internal Pipeline Specialists (`user_selectable=False`)

| Specialist | Trigger | MCP Servers | Role |
|---|---|---|---|
| **`readability`** | `Ctrl+E` | `memorable` | Rewrites the latest response into clear prose in your voice using Memorable writing rules. |
| **`save_research_specialist`** | `Ctrl+S` | `memorable`, `noteking` | Formats the session summary with Memorable rules and saves it to **NoteKing** (`noteking_create_note`). |
| **`save_to_notebook_specialist`** | `Ctrl+Y` | `memorable`, `jupyter` | Formats key findings and persists them into a **Jupyter notebook** via `jupyter-mcp-server`. |

---

## 🚀 Quickstart

### Prerequisites
- Python 3.12 or higher
- [uv](https://docs.astral.sh/uv/)
- [Node.js](https://nodejs.org/) (used by `npx` for the Cinderblock, `memorable-mcp`, and `noteking-mcp` servers)
- `com` binary from [`octo-com`](https://github.com/octopus-harness/octo-com) on your `$PATH`
- An OpenAI-compatible LLM endpoint (e.g., Ollama, vLLM, or OpenAI)
- *(Optional for `Ctrl+Y`)* `jupyter-mcp-server` configured in [`mcp_config.json`](mcp_config.json)

### Installation

```bash
git clone https://github.com/octopus-harness/agent-octopus.git
cd agent-octopus
uv sync
```

### Configure Starter Runbooks (`octo-com-runbooks`)

Clone [`octo-com-runbooks`](https://github.com/octopus-harness/octo-com-runbooks) for the starter `$$` commands that power the agents out of the box before you customize them for your own workflow:

```bash
git clone https://github.com/octopus-harness/octo-com-runbooks.git
com config set-dir ./octo-com-runbooks
# Or set OCTO_COMMANDS_DIR=/path/to/octo-com-runbooks
```

Create a `.env` file in the project root to configure your LLM endpoint, `mcp_config.json` path, and optional Cinderblock web URLs (see [`src/agent_octopus/config.py`](src/agent_octopus/config.py)):

```env
OLLAMA_API_BASE=http://localhost:11434/v1
OLLAMA_MODEL=Qwen3.6-35B-A3B-NVFP4
OLLAMA_API_KEY=ollama
MCP_CONFIG_PATH=mcp_config.json
COM_BIN=com
LOGFIRE_TOKEN=

# Optional Cinderblock web UI base URLs (used for report links)
SYNCRETICA_WEB_URL=http://localhost:3002
STATESMAN_WEB_URL=http://localhost:3003
ASTRONOMER_WEB_URL=http://localhost:3004
BIOLOGIST_WEB_URL=http://localhost:3005
CHEMIST_WEB_URL=http://localhost:3006
PHYSICIST_WEB_URL=http://localhost:3007
```

---

## 💻 Usage

### Interactive REPL Mode
Start the interactive terminal UI:
```bash
uv run octo
```
You can also jump straight into a specialist without the startup menu:
```bash
uv run octo --specialist mythologist
```

Inside the REPL:
- Type `$` or press `Tab` to autocomplete `$$` commands scoped to your active specialist's category.
- Type a command index (e.g., `1` or `1 Apollo`) or full command (`$$god_find Apollo`), or ask in natural language.
- Use `↑`/`↓` arrows when **Recommended Plan** options appear to select a follow-up action.
- Use the bottom shortcut bar: `Ctrl+E` (Readability), `Ctrl+S` (Save to NoteKing), `Ctrl+Y` (Save to Jupyter Notebook), `Ctrl+U` (Switch specialist / new session), `Ctrl+Q` (Exit).

### Single-Shot Execution
Pass both `--specialist` and `-c` / `--once` to run a single prompt or runbook and exit:
```bash
uv run octo --specialist mythologist -c "$$god_find Apollo"
uv run octo --specialist astronomer -c "$$astronomer_find TRAPPIST-1"
```

### Runtime Flag Overrides
```bash
uv run octo --model gpt-4o --api-base https://api.openai.com/v1
uv run octo --mcp-config /path/to/custom_mcp.json
uv run octo --logfire-console  # View live Pydantic AI OpenTelemetry spans in terminal
```

---

## 🧩 Extending with New Specialists & MCPs

To add a new research domain or MCP server:
1. Add the server definition in [`mcp_config.json`](mcp_config.json).
2. Add the specialist identifier to `SpecialistName` in [`src/agent_octopus/models.py`](src/agent_octopus/models.py).
3. Create `src/agent_octopus/specialists/<name>.py` defining a `SpecialistDefinition` with its `com_categories` and `mcp_servers`, and register it in [`src/agent_octopus/specialists/__init__.py`](src/agent_octopus/specialists/__init__.py).
4. *(Optional)* Map `<domain>_save_research` and `<domain>_save_to_notebook` in [`src/agent_octopus/orchestrator.py`](src/agent_octopus/orchestrator.py) (`CINDERBLOCK_SAVE_COMMANDS` / `CINDERBLOCK_SAVE_TO_NOTEBOOK_COMMANDS`) so `Ctrl+S` and `Ctrl+Y` resolve your domain's save runbooks automatically.
5. Author matching runbooks with `com add <name> --category <category>`.

---

## 🔍 Observability with Pydantic Logfire

Agent Octopus includes native telemetry via **[Pydantic Logfire](https://pydantic.dev/logfire)**:
- Specialist runs, MCP tool calls, and LLM completions are instrumented.
- Set `LOGFIRE_TOKEN` in `.env` to stream traces to the Logfire dashboard, or pass `--logfire-console` to inspect spans in your terminal.

---

## 🧪 Testing

Run the test suite via `pytest`:
```bash
uv run pytest
```

---

## 📄 License

MIT
