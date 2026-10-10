---
name: openalex-api
description: Search OpenAlex academic metadata through Literature Scout's discovery CLI or read-only MCP tools using the current user's API key.
---

# OpenAlex discovery

Use the installed `query_openalex` MCP tool for small metadata queries or `lit-scout scout --help` for paginated candidate retrieval. The full `lit-scout run` command creates a workspace and supplies stage paths automatically.

Read `docs/configuration.md` if the user's OpenAlex key is missing. Do not put it into arguments or output. Select year, document-type and citation filters from the research request. Keyword search is the default; semantic availability and quota depend on the provider.

Inspect provider IDs/DOIs, abstracts, missing fields and duplicates. A synthetic topic index is not an original abstract. Retrieval errors must be reported separately from valid zero results. Prefer `get_author_profile_and_graph` for author candidates, and verify identity/institution before drawing conclusions.
