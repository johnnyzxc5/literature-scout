---
name: notebooklm-oracle
description: Consult the current user's explicitly selected NotebookLM notebooks through Literature Scout for supplementary theoretical context or notebook source answers.
---

# NotebookLM consultation

Read `docs/notebooklm.md`. This optional integration uses the unofficial notebooklm-py client and the user's authenticated profile/storage. No author API key or service-account file is required.

Use `lit-scout oracle --action list` to discover the user's notebooks when needed. Query the notebook selected by the user with `--action ask --notebook_id ... --question ...`, or the equivalent read-only MCP tools. Avoid broad consultation of unrelated notebooks.

If authentication is missing/expired, report the need for an explicit `notebooklm login`. Do not copy someone else's cookies or open a login session during unattended screening. Notebook answers are supplementary context; preserve source references when available and state missing/uncertain evidence.
