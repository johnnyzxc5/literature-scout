---
name: notebooklm-ingest
description: Preview and upload explicitly selected files or URLs to the current user's NotebookLM notebook through Literature Scout, preserving originals and source receipts.
---

# Portable source ingestion

Read `docs/notebooklm.md` and run `lit-scout ingest --help`. Collect only the files/URLs assigned by the user. The included tool accepts selected files and URLs; it does not depend on external personal conversion or PDF-volume scripts.

Preview with repeated `--file` or `--url` arguments. No account access occurs during preview. Inspect the plan and confirm the notebook from the user's instructions before an authorized upload.

When upload is requested, add `--upload --notebook_id ...` and use the user's authenticated profile. Inspect the final status, source IDs and private receipt. Successful source IDs are recorded before readiness polling; retries can wait on acknowledged uploads without duplicating them. Stop on unresolved service/authentication failures and preserve the receipt.

Do not delete/replace existing sources or remove original files automatically. Unsupported file conversion requires a separately supported tool and an appropriate user request. Never publish source content, session credentials or private receipts.
