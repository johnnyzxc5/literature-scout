# Literature Scout agent instructions

This repository contains a CLI research pipeline, optional read-only MCP queries, and portable agent skills in `.agents/skills/`. Read the relevant skill when installing or operating a tool. Skill paths and commands are relative to this checkout; use the active virtual environment rather than an author's machine-specific interpreter.

- Install using `scripts/bootstrap.ps1` on Windows or `scripts/bootstrap.sh` on macOS/Linux. For manual installation, use a virtual environment and `python -m pip install -e ".[all]"`. Do not install into system Python by default.
- `lit-scout init` creates empty private configuration and preserves existing values. `lit-scout demo` needs no keys, account access or Ollama. Run it before attempting live integration.
- Credentials belong to the current user. Use their private `.env`/environment or SDK profile. Never copy credentials, cookies, notebook catalogs or research outputs from another installation. Never print secret values or full environment dumps.
- Live screening requires the user's OpenAlex key and an available model at `OLLAMA_HOST`. Use `doctor --online`; the model is configurable. Do not download a large model, open a browser or authenticate an account without the user's request covering that action.
- Research requests authorize discovery and local screening. Export to Zotero or upload sources to NotebookLM only when requested. Use `--zotero` or `ingest --upload` for that explicitly authorized operation. Ingestion previews are local and preserve originals. Do not delete unrelated cloud data or perform an automatic cleanup/rollback.
- Execute screening stages sequentially against a given workspace/cache. Keep stdout JSON-only and send progress to stderr. Wait for a stage's exit and inspect its result; empty results can be legitimate, while failed services must not be represented as success.
- The output dossier records model suggestions and provider metadata. Inspect source evidence and report limitations. The tool does not independently verify scientific correctness or implement a complete systematic review protocol.
- Retain upload receipts after failures. They contain acknowledged item/source IDs and help resume without repeating confirmed writes. Do not include private receipts in commits.
- For code changes, run compilation, `ruff check .`, relevant tests and `scripts/check_public_tree.py` before committing. Use synthetic providers/clients in tests. Never contact personal cloud libraries during CI.

See [configuration](docs/configuration.md), [tools](docs/tools.md), [agent setup](docs/agents.md) and [architecture](docs/architecture.md) for maintained contracts.
