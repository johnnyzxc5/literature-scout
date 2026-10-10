<p align="center"><img src="docs/assets/banner.svg" alt="Literature Scout — discover, screen, organize" width="100%"></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-67e8c0" alt="MIT license"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-80bfff" alt="Python 3.10 or newer">
  <a href="https://github.com/johnnyzxc5/literature-scout/actions/workflows/ci.yml"><img src="https://github.com/johnnyzxc5/literature-scout/actions/workflows/ci.yml/badge.svg" alt="Tests"></a>
  <a href="README.es.md">Español</a>
</p>

**An academic research toolkit for people and AI agents.** Discover papers with OpenAlex, enrich metadata with Semantic Scholar, screen candidates with your own Ollama model, and optionally organize the results in Zotero or consult your NotebookLM notebooks.

Works on Windows, macOS and Linux. Bring your own credentials. No author's keys, notebooks, research collections or account state are included.

### What you get

| Capability | Included |
| --- | --- |
| Discovery | Keyword or semantic OpenAlex search, pagination, citation/year filters and deduplication |
| Screening | Local model prompts for integrity, relevance, prioritization and a second review |
| Research records | JSON stage outputs, a Markdown dossier, rejection history and a run summary |
| Zotero | Explicit opt-in export to your user or group library |
| NotebookLM | Optional notebook consultation and explicit source ingestion |
| Agents | `AGENTS.md`, seven portable skills, a CLI and nine read-only MCP tools |
| Setup | Python package, per-user `.env`, bootstrap scripts, offline demo and CI |

This is a **CLI and MCP toolkit**. Model assessments are suggestions based on retrieved metadata; review them yourself. The second review does not make this a complete PRISMA-compliant systematic review system.

### Install and try it

Requires Python 3.10+ and Git. Clone this repository, then use the bootstrap script for your platform:

```powershell
git clone https://github.com/johnnyzxc5/literature-scout.git
cd literature-scout
powershell -ExecutionPolicy Bypass -File scripts/bootstrap.ps1
```

```sh
git clone https://github.com/johnnyzxc5/literature-scout.git
cd literature-scout
sh scripts/bootstrap.sh
```

Both scripts install all integrations in `.venv`, create an empty private `.env` without overwriting one, and run a **synthetic offline demo**. They do not authenticate accounts or download a model. For the core tools only, pass `-Extras ""` on Windows or `""` to the shell script.

Manual installation:

```sh
python -m venv .venv
# Activate .venv for your shell, or use its Python executable directly.
python -m pip install -e ".[all]"
lit-scout init
lit-scout demo
```

Activate with `.venv\Scripts\Activate.ps1` on Windows or `source .venv/bin/activate` in Bash/Zsh. If activation is restricted, use `.venv\Scripts\lit-scout.exe` or `.venv/bin/lit-scout` directly.

### Run a live literature search

1. Obtain your own [OpenAlex API key](https://openalex.org/settings/api) and fill `OPENALEX_API_KEY` in `.env`.
2. Install [Ollama](https://ollama.com/download), start it, and download the model selected in `.env`. The example uses [Qwen3 8B](https://ollama.com/library/qwen3:8b); you can choose a model suited to your hardware.
3. Check the setup and run a search:

```sh
ollama pull qwen3:8b
lit-scout doctor --online
lit-scout run --project "Control review" --search "Geometric control" --query "structure preserving control" --start_year 2020 --end_year 2026 --cuota 5 --campo_estudio "Geometric control" --banderas_rojas "Exclude unrelated application domains; require a clear control contribution."
```

Outputs go to `data/projects/Proyecto_Control_review/Busqueda_Geometric_control/`. The final `judge_final.json`, `dossier_investigacion.md` and `run_summary.json` are designed for inspection and downstream use. `lit-scout run --help` shows all filters. Spanish argument names and data fields are preserved from the original pipeline.

Add `--zotero` to export after configuring your own `ZOTERO_LIBRARY_ID`, `ZOTERO_LIBRARY_TYPE` and `ZOTERO_API_KEY`. Source ingestion likewise requires `--upload`; previewing an ingestion performs no account access. Credentials alone never enable either write operation.

### Connect an agent

Tell your agent:

> Read AGENTS.md and .agents/skills/install-literature-scout/SKILL.md. Install this repository, run the offline demo, and help me configure my own providers. Do not display my credentials.

For any MCP client, use the installed CLI with stdio:

```json
{
  "mcpServers": {
    "literature-scout": {
      "command": "/absolute/path/to/.venv/bin/lit-scout",
      "args": ["--env-file", "/absolute/path/to/my/.env", "mcp"]
    }
  }
}
```

On Windows use the absolute `.venv\Scripts\lit-scout.exe` path. Configure per-user paths; the example is not a file to copy unchanged. See [agent setup](docs/agents.md) and [MCP setup](docs/mcp.md).

```mermaid
flowchart LR
    A[OpenAlex] --> B[Scout]
    S[Semantic Scholar] -. optional .-> B
    B --> C[Integrity screening]
    Q[Your SCImago CSV] -. optional evidence .-> C
    C --> D[Relevance and second review]
    O[Your Ollama model] --> C
    O --> D
    N[Your NotebookLM notebooks] -. optional consultation .-> D
    D --> R[Local JSON and Markdown records]
    R -. explicit export .-> Z[Your Zotero library]
```

### Documentation

- [Configuration and credentials](docs/configuration.md)
- [Installation and agent skills](docs/agents.md)
- [CLI tools and output contracts](docs/tools.md)
- [NotebookLM consultation and ingestion](docs/notebooklm.md)
- [MCP and Docker](docs/mcp.md)
- [Architecture, limitations and validation](docs/architecture.md)
- [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

### Development

```sh
python -m pip install -e ".[all,dev]"
python -m compileall -q tools mcp_academic_server
ruff check .
pytest
python scripts/check_public_tree.py
python -m build
```

CI exercises Windows and Linux without real credentials, model downloads or cloud writes. Live services and model quality need separate validation with your own accounts.

MIT © 2026 Johnny Garcia. Provider services, models, data and dependencies retain their own licenses and terms.
