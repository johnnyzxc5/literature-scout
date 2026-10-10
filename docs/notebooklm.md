# NotebookLM integration

NotebookLM is optional. Literature Scout uses [notebooklm-py](https://github.com/teng-lin/notebooklm-py), an unofficial client. It uses the current user's authenticated session; it does not use a shared author key or a Google service-account file. The integration may need changes if NotebookLM changes its private API.

Install the optional integration and authenticate explicitly:

```sh
python -m pip install -e ".[notebooklm]"
notebooklm login
lit-scout oracle --action list
```

The SDK manages its own profile/session storage. To choose a specific user's session, set `NOTEBOOKLM_STORAGE_PATH` to that user's private `storage_state.json`. Browser login requires user participation. Literature Scout does not launch a browser or automatically log in while running the pipeline. Never commit session cookies or copy another person's session into an installation.

## Consult selected notebooks

`lit-scout oracle --action ask --notebook_id YOUR_NOTEBOOK_ID --question "..."` performs a notebook query. A live pipeline can optionally receive `--notebook_ids "ID_ONE,ID_TWO"`; the judge queries those notebooks only when its prompt requests additional context. Returned context is supplementary evidence, not proof that a paper satisfies the review criteria.

Add optional per-notebook context descriptions to `data/metadata/notebook_summaries.json` as a JSON object mapping your notebook IDs to descriptions. Start empty; the repository includes no notebook catalog.

## Ingest explicitly selected files or URLs

```sh
lit-scout ingest --file /path/to/paper.pdf --url https://example.org/article
lit-scout ingest --file /path/to/paper.pdf --notebook_id YOUR_NOTEBOOK_ID --upload
```

The first command previews a plan locally; no cloud account is accessed. `--upload` uploads the selected sources and waits up to `--timeout` seconds per source. A private receipt records source IDs before waiting, so a retry can wait for an existing upload without duplicating it. Keep the receipt when retrying. A source you deleted manually may require you to remove its specific receipt entry before uploading again.

Source upload sends the selected content to NotebookLM. Original files are preserved. No existing NotebookLM sources are deleted or replaced automatically. Failed batches exit unsuccessfully and retain receipts. Provider file support, quotas and processing limits apply; this tool does not convert Office documents or bypass those limits.

The original personal PDF conversion/volume-management skill depended on scripts outside the research repository. That unrelated suite is not redistributed. The included `notebooklm-ingest` skill provides a supported portable source-ingestion workflow.
