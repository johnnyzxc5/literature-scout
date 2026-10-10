---
name: install-literature-scout
description: Install or configure a cloned Literature Scout research toolkit for the current user and verify its offline CLI or optional MCP connection.
---

# Install Literature Scout

Locate the user's checkout and read its `AGENTS.md` and `docs/agents.md`. Use Python 3.10+ in a dedicated virtual environment. Run the matching bootstrap script or install `.[all]` manually with that environment's Python. Propagate installation errors rather than continuing with missing dependencies.

Run `lit-scout init`, then `lit-scout demo`. Check the JSON result and inspect the synthetic dossier. Preserve an existing `.env` and use each user's own credentials. Read `docs/configuration.md` for provider fields; report missing field names without displaying values.

For a live search, check `doctor --online` and choose a downloaded Ollama model suited to the user's machine. Authentication and model downloads may need user participation; perform them only when covered by the installation request. Do not import an author's keys or sessions.

If requested, register portable skills with `python scripts/install_skills.py --target /chosen/skills/directory`. Existing skills are skipped unless `--overwrite` was explicitly chosen. For MCP, read `docs/mcp.md` and use absolute executable/configuration paths. Finish by reporting which local verification passed and which integrations remain unconfigured.
