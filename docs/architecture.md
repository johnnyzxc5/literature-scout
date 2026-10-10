# Architecture and limitations

`tools/research_pipeline.py` runs the stages sequentially using the current Python interpreter. Subprocesses stream progress to stderr and return JSON on stdout. The orchestrator validates each output, persists it, and stops on nonzero exits or invalid JSON. Final success is returned only after requested export completes successfully.

Configuration is centralized in `tools/config.py`. Credentials come from environment variables or the selected private `.env`. Relative data paths resolve against the working directory, and workspace paths passed between stages are absolute. State writes use atomic replacement. Names cannot escape the data directory through path separators.

Live discovery uses OpenAlex. Semantic Scholar can enrich DOI metadata and provide snippets when available. The local integrity stage consults venue evidence and an LLM; the judge stage performs relevance screening, prioritization and a second review. NotebookLM consultation is optional. Zotero and source uploads require explicit write operations.

## Practical limits

- Retrieval coverage and abstracts depend on providers. An unavailable abstract may be represented by a clearly labeled synthetic topic index; this is not the paper's abstract or full text.
- Model screening and reputation proxies can be wrong. Repeated prompts are not independent expert review. Inspect the local dossier and source papers before using decisions in research.
- SCImago quartiles are optional evidence. They do not certify a venue or enforce a strict acceptance cutoff. Book candidates retain the original pipeline's integrity-stage bypass; they still undergo relevance screening.
- Accepted local history avoids repeated screening. The integrity cache is shared and does not fingerprint criteria/model changes. Use a new cache/workspace when changing review methodology.
- Screening is sequential. Do not run two pipelines against the same workspace/cache concurrently; atomic replacement does not implement multi-process locking.
- Provider errors and inference failures abort the run. Earlier stage artifacts remain available. A partial cloud write retains its receipt; the toolkit does not delete cloud data automatically.
- `total_papers_saved` means accepted records saved locally. The `zotero` object separately reports export results.
- The synthetic demo checks installation and output formats. It does not call providers or validate model screening quality.
- NotebookLM is an optional unofficial integration. PDF volume creation and Office conversion from the author's separate personal toolkit are not bundled.

## Public release provenance

This release was prepared from the original research-tool code using a fresh Git history. Personal research outputs, notebook metadata, historical commits, account files, copied API manuals, compiled caches and third-party CSV/PDF datasets were not imported. The source, portable tools, supported agent instructions and configuration templates are distributed under MIT.

## Validation

The test suite uses synthetic provider responses and simulated clients. It verifies JSON contracts, privacy boundaries, candidate processing, propagation of failures, local paths, cloud opt-in behavior, receipts, package/CLI installation and MCP discovery. CI runs on Windows and Linux with Python 3.10 and 3.12. It does not require personal keys, an Ollama model or cloud account writes. Docker and real-account workflows require separate live checks.
