---
name: zotero-api
description: Export inspected Literature Scout candidates to the current user's Zotero user or group library and inspect or resume acknowledged partial uploads.
---

# Zotero export

Read `docs/configuration.md` and `docs/tools.md`. Use the user's library ID, library type and API key. The repository provides no shared credentials.

Export only when requested. `lit-scout run --zotero` creates named collections after screening; direct `lit-scout zotero --action upload` exports an inspected candidate JSON to an explicit collection key. Verify the target before writing.

Inspect `uploaded_items`, `failed_items`, `skipped_items`, exit status and `upload_receipt.json`. Retain the receipt for retries: acknowledged metadata items are reused if note creation failed, and completed entries are skipped. If a response was lost, inspect the library before retrying because remote writes are not transactional. Never delete the user's existing items as an automatic rollback.

Report cloud item IDs only in the user's private context; do not add receipts or API keys to the repository.
