<p align="center"><img src="docs/assets/banner.svg" alt="Literature Scout — discover, screen, organize" width="100%"></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-67e8c0" alt="MIT license"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-80bfff" alt="Python 3.10 or newer">
  <a href="https://github.com/johnnyzxc5/literature-scout/actions/workflows/ci.yml"><img src="https://github.com/johnnyzxc5/literature-scout/actions/workflows/ci.yml/badge.svg" alt="Tests"></a>
  <a href="README.es.md">Español</a>
</p>

**You search for a topic and get hundreds of papers. Which ones deserve your time?**

Literature Scout does the first pass for you. It searches in [OpenAlex](https://openalex.org), and a language model that runs on your own computer reads each title and abstract. For every paper it writes down whether it kept it or not, and why. Then you read the reasons, and you decide.

```mermaid
flowchart LR
    A[You describe<br>what you look for] --> B[Search in<br>OpenAlex]
    B --> C{Does it look like<br>a serious source?}
    C -- yes --> D{Is it about<br>your topic?}
    D -- yes --> E{Does a second<br>review agree?}
    E -- yes --> F[A list with priorities<br>and reasons]
    C -- no --> G[Discarded,<br>with the reason]
    D -- no --> G
    E -- no --> G
```

It works on Windows, macOS and Linux, from the terminal or from an AI agent.

## Try it without any account

You need Python 3.10 or newer and Git.

```powershell
# Windows
git clone https://github.com/johnnyzxc5/literature-scout.git
cd literature-scout
powershell -ExecutionPolicy Bypass -File scripts/bootstrap.ps1
```

```sh
# macOS / Linux
git clone https://github.com/johnnyzxc5/literature-scout.git
cd literature-scout
sh scripts/bootstrap.sh
```

This installs everything inside the folder and runs a demonstration with one invented paper, which does not connect to any service. When it finishes, open `data/projects/Proyecto_Demo/Busqueda_Synthetic_literature/`: these are the same files that a real search leaves.

You can repeat the demonstration with `lit-scout demo`. If the terminal can't find the command, use `.venv\Scripts\lit-scout.exe` on Windows or `.venv/bin/lit-scout` on macOS and Linux.

## Your first real search

You need two things, and both are yours: an [OpenAlex key](https://openalex.org/settings/api) and a model in [Ollama](https://ollama.com/download).

1. Write your key in the file `.env`, after `OPENALEX_API_KEY=`.
2. Start Ollama and download the model. The example uses [Qwen3 8B](https://ollama.com/library/qwen3:8b), and you can choose another one that fits your computer.
3. Check that everything is ready, and search:

```sh
ollama pull qwen3:8b
lit-scout doctor --online
lit-scout run --project "Control review" --search "Geometric control" --query "structure preserving control" --start_year 2020 --end_year 2026 --cuota 5 --campo_estudio "Geometric control" --banderas_rojas "Exclude unrelated application domains; require a clear control contribution."
```

**[Your first search, step by step](docs/first-search.md)** explains each part of that command, how to describe what you want, and how to read the result.

## What it does not do

* It does not read the whole paper. It decides with the title, the abstract and data such as the year, the journal and the citations. When the abstract is not clear, it can ask Semantic Scholar for a fragment of the text.
* It does not look at everything. If you ask for 5 papers, it examines 10 at most, unless you [tell it to examine more](docs/first-search.md#5-search-again).
* Its answers are suggestions, and it can be wrong in both directions. The second review uses the same model, so it is not the opinion of another expert.
* It is not a complete systematic review, such as PRISMA. It can help you with the first step of one.

## What else it can do

| You want to | Read |
|---|---|
| Save the chosen papers in your Zotero library | [Configuration](docs/configuration.md). You have to add `--zotero` each time |
| Ask your NotebookLM notebooks when the model has a doubt | [NotebookLM](docs/notebooklm.md) |
| Use it from an AI agent, with seven ready-made skills | [Agents](docs/agents.md) |
| Connect its nine read-only tools to any MCP client | [MCP](docs/mcp.md) |
| Use each step separately, or read the files from another program | [Tools and files](docs/tools.md) |
| Know how it works inside, and its limits | [Architecture](docs/architecture.md) |

It never writes in your Zotero or NotebookLM unless you ask for it in that command. Saving your keys is not enough.

If you prefer that your agent installs it, tell it:

> Read AGENTS.md and .agents/skills/install-literature-scout/SKILL.md. Install this repository, run the offline demo, and help me configure my own providers. Do not display my credentials.

## Help to improve it

```sh
python -m pip install -e ".[all,dev]"
python -m compileall -q tools mcp_academic_server
ruff check .
pytest
python scripts/check_public_tree.py
python -m build
```

The tests run on Windows and Linux without keys, models or accounts, so they do not tell you how good the choices of a model are. See [Contributing](CONTRIBUTING.md) and [Security](SECURITY.md).

[MIT license](LICENSE), © 2026 Johnny Garcia. The services, the models, the data and the libraries that it uses have [their own licenses and terms](THIRD_PARTY_NOTICES.md). The repository does not include keys, notebooks or collections of its author.
