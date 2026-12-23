# Configuration

## Install only what you need

Both bootstrap scripts install all integrations in `.venv`, create an empty private `.env` without overwriting one, and run a **synthetic offline demo**. They do not authenticate accounts or download a model. For the core tools only, pass `-Extras ""` on Windows or `""` to the shell script.

To install by hand:

```sh
python -m venv .venv
# Activate .venv for your shell, or use its Python executable directly.
python -m pip install -e ".[all]"
lit-scout init
lit-scout demo
```

Activate with `.venv\Scripts\Activate.ps1` on Windows or `source .venv/bin/activate` in Bash/Zsh. If activation is restricted, use `.venv\Scripts\lit-scout.exe` or `.venv/bin/lit-scout` directly.

## Keys and settings

Run `lit-scout init` once in your checkout or working directory. It creates an empty `.env` and private output folders, and preserves any existing `.env`. Shell environment variables override the file. `.env.example` documents the same defaults.

Use `lit-scout --env-file /absolute/path/to/.env --data-dir /private/output run ...` to select another user's configuration. Global options go before the command. For direct Python scripts, use `LITERATURE_SCOUT_ENV_FILE` and `LITERATURE_SCOUT_DATA_DIR`. Relative paths resolve against the process working directory; use absolute paths for unattended agents and multiple installations.

| Variable | Used by | Configuration |
| --- | --- | --- |
| `OPENALEX_API_KEY` | Scout and OpenAlex MCP tools | Your own key from [OpenAlex settings](https://openalex.org/settings/api); required by live pipeline runs |
| `SEMANTIC_SCHOLAR_API_KEY` | Optional enrichment/snippets, Semantic Scholar MCP | Your own [Semantic Scholar key](https://www.semanticscholar.org/product/api); enrichment is skipped if empty |
| `ACADEMIC_CONTACT_EMAIL` | MCP provider user agent and Unpaywall | Your contact address; required only for Unpaywall |
| `ZOTERO_LIBRARY_ID` | Explicit Zotero export | User ID or group ID from your own account |
| `ZOTERO_LIBRARY_TYPE` | Explicit Zotero export | `user` (default) or `group` |
| `ZOTERO_API_KEY` | Explicit Zotero export | Your [Zotero API key](https://www.zotero.org/settings/keys) with access to the target library |
| `OLLAMA_HOST` | Screening | `http://127.0.0.1:11434` by default; any reachable Ollama instance |
| `OLLAMA_MODEL` | Screening | `qwen3:8b` example; choose and download your own model |
| `OLLAMA_NUM_CTX` | Screening | Context length, default `8192`; tune for your model and hardware |
| `OLLAMA_NUM_PREDICT` | Screening | Generation budget, default `1024`; finite to bound each decision |
| `OLLAMA_TIMEOUT` | Screening | Request timeout in seconds, default `300` |
| `LITERATURE_SCOUT_DATA_DIR` | Local records | `./data` by default; keep custom output outside versioned source |
| `SCIMAGO_CSV_PATH` | Optional venue evidence | Your own SCImago CSV path; empty disables local quartile evidence |
| `NOTEBOOKLM_STORAGE_PATH` | Optional NotebookLM | Path to your own `storage_state.json`; empty uses the SDK's configured profile |
| `MCP_HOST` / `MCP_PORT` | HTTP MCP | Loopback / `8080`; stdio is the default transport |

`lit-scout doctor` reports configuration presence without credential values. `doctor --online` also checks that Ollama can find the selected model and exits unsuccessfully if OpenAlex or Ollama configuration is missing. It does not validate provider authentication, contact NotebookLM, run inference or write cloud data. A live search validates provider access.

The core pipeline runs without Zotero or NotebookLM. `--zotero` authorizes collection/item creation for that run; supplying keys alone does not. Optional NotebookLM consultation only occurs when notebook IDs are supplied. Each user authenticates separately.

The SCImago loader expects a semicolon-separated CSV with `SJR Best Quartile` and `Issn` columns. `Q1` accepts Q1 venue evidence; `Q2` accepts Q1 and Q2. This evidence informs integrity screening and is **not an enforced quartile-only acceptance rule**. Citation thresholds, venue proxies and LLM judgments are different signals. The repository does not redistribute this dataset.

Never put API keys in command arguments, agent instructions, notebooks, issues or tracked files. Private session files, service-account files and research output are ignored by default; custom output directories must be excluded separately.
