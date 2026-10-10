---
name: semantic-scholar-api
description: Query or enrich scholarly metadata using Literature Scout's Semantic Scholar integration, including optional abstract rescue and available snippets.
---

# Semantic Scholar metadata

Use `query_semantic_scholar` through MCP for direct queries. Scout optionally enriches DOI metadata when `SEMANTIC_SCHOLAR_API_KEY` is set; the judge can request available snippets. Use the current user's credentials and respect provider rate limits.

Abstracts, TLDRs, citation metrics and snippets can be absent. Treat snippets as excerpts, not full-text access or complete paper evidence. Preserve the source DOI/ID, and describe missing evidence rather than fabricating it. If enrichment fails, distinguish this optional stage from a fatal primary discovery failure.

For pipeline behavior and fields, read `docs/tools.md`; for key configuration read `docs/configuration.md`.
