# Install and operate with an agent

Clone the repository, read `AGENTS.md`, and use the `install-literature-scout` skill. Both bootstrap scripts create `.venv`, install optional integrations, initialize empty configuration and run the synthetic offline demo. They preserve an existing `.env`. For lightweight setup, install the base package and enable extras later.

Every user needs their own configuration and output directory. Use `--env-file` and `--data-dir` before the CLI command when an agent's working directory differs from the user's checkout. The executable can be invoked by absolute path without activating the environment.

The repository contains these skills:

| Skill | Purpose |
| --- | --- |
| `install-literature-scout` | Install and verify a user's CLI/MCP setup |
| `research-pipeline` | Discover, screen and record literature |
| `openalex-api` | Academic discovery and author candidates |
| `semantic-scholar-api` | Metadata enrichment and snippets |
| `zotero-api` | Explicit export and partial-upload receipts |
| `notebooklm-oracle` | Selected-notebook consultation |
| `notebooklm-ingest` | Preview and explicit source upload |

Agents whose harness discovers `.agents/skills/` can use the repository skills directly. To install them into another harness's supported skill directory:

```sh
python scripts/install_skills.py --target /absolute/path/to/your/skills
```

The default target is the current user's `~/.agents/skills`. Existing directories are skipped. `--overwrite` updates only these named skill directories. The script does not authenticate providers or modify unrelated agent settings. Skill files point to maintained repository documentation; the agent must locate the Literature Scout checkout after a global skill installation.

For MCP, use the absolute virtual-environment CLI path and private `.env` path as shown in [MCP setup](mcp.md). Clients have different configuration formats; adapt the example to your client instead of assuming automatic registration. The server exposes nine read-only tools. Longer pipeline runs and authorized uploads remain CLI operations.

An installation is usable locally when the demo returns a successful JSON receipt and its dossier exists. A live pipeline additionally needs the user's OpenAlex key, a running Ollama instance and a downloaded compatible model. Zotero and NotebookLM are optional and configured independently; do not treat an absent optional integration as a failed base installation.
