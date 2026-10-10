# CLI tools and contracts

The installed command is `lit-scout`; `literature-scout` is an alias. Run `lit-scout --help` for routing and `lit-scout run --help` for pipeline flags. For individual tools, use `python -m tools.tool_scout --help`, etc. Direct `python tools/tool_scout.py --help` execution is supported too.

| Command | Python module | Role |
| --- | --- | --- |
| `init` | `tools.cli` | Create private empty configuration and output folders |
| `doctor` | `tools.cli` | Report setup without printing credentials |
| `demo` | `tools.cli` | Write synthetic output fixtures without network or inference |
| `run` | `tools.research_pipeline` | Sequence discovery, screening and optional export |
| `workspace` | `tools.tool_workspace` | List/create local workspaces; optional account access through explicit flags |
| `scout` | `tools.tool_scout` | Retrieve and enrich candidates |
| `aduana` | `tools.tool_aduana` | Integrity and venue-evidence screening |
| `judge` | `tools.tool_judge` | Relevance, prioritization and second-review prompts |
| `oracle` | `tools.tool_oracle` | List or query your NotebookLM notebooks |
| `zotero` | `tools.tool_zotero` | Upload an inspected candidate file with a local receipt |
| `ingest` | `tools.tool_ingest` | Preview or upload selected NotebookLM sources |
| `mcp` | `mcp_academic_server.server` | Run the read-only MCP server |

## Output contracts

Tools reserve stdout for one JSON result. Human-readable progress and errors go to stderr. `--help` uses normal argparse text. A fatal failure returns a nonzero exit code. Successful empty searches return an empty candidate list, while HTTP/authentication failures exit unsuccessfully.

Each live run stores:

| File | Contract |
| --- | --- |
| `scout_candidatos.json` | JSON list of normalized provider metadata |
| `aduana_aprobados.json` | JSON list surviving integrity screening |
| `judge_final.json` | JSON list enriched with `prioridad`, `ajuste_estrategico`, `prestigio`, `motivo_juez`, `critica_auditor`, `snippet_rayosx` |
| `memoria_local.json` | Paper IDs mapped to local decisions; accepted/rejected history informs later discovery |
| `dossier_investigacion.md` | Inspection-friendly record of decisions and supporting metadata |
| `run_summary.json` | Successful run counts, workspace location and Zotero status |
| `upload_receipt.json` | Zotero IDs/results for explicit exports, including partial failures |

The optional central integrity cache is stored in `data/metadata/aduana_global_cache.json`. Cached integrity judgments are reused across projects. To re-screen with different integrity criteria or models, use a separate `--aduana_global_path`; `--reevaluate_local True` reconsiders discovery exclusions but does not invalidate approved integrity cache entries. Research records are personal output and are not committed.

## Examples

```sh
lit-scout workspace --action list
lit-scout workspace --action setup --project "My review" --search "My topic"
lit-scout workspace --action list --notebooks
lit-scout oracle --action list
lit-scout oracle --action ask --notebook_id YOUR_NOTEBOOK_ID --question "Explain this theory using the notebook's sources."
lit-scout ingest --file /path/to/selected.pdf
lit-scout ingest --file /path/to/selected.pdf --notebook_id YOUR_NOTEBOOK_ID --upload
```

`--zotero` on workspace setup creates collections only. On `run`, it also exports approved results. Direct Zotero export uses `lit-scout zotero --action upload --final_candidates_file /path/to/judge_final.json --zotero_collection_key YOUR_COLLECTION_KEY` and is itself an explicit write operation.
