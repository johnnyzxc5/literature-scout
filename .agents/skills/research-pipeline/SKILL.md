---
name: research-pipeline
description: Discover and screen scientific literature with an installed Literature Scout pipeline, recording local decisions and optionally exporting to a user-authorized Zotero library.
---

# Research pipeline

Use `lit-scout run --help` and the checkout's `docs/tools.md` for arguments. Confirm the topic, date range and exclusion criteria from the user's request; infer routine defaults when reasonable. Set an explicit project/search name and a quota suited to the request.

Check configuration with `doctor --online` before a live run. Execute the pipeline sequentially, using the configured model. Progress is stderr; stdout is JSON. Inspect exit status, `counts`, `judge_final.json` and the dossier. An empty accepted set is a valid outcome; do not equate it to a service failure or force acceptance.

Use a fresh cache/workspace when changing integrity criteria or model; approved integrity judgments are otherwise reused. Read `docs/architecture.md` before interpreting venue scores or model assessments. Describe the evidence and limitations instead of treating generated ratings as expert verification.

Add `--notebook_ids` only for the user's selected notebooks. Add `--zotero` only for requested export. Preserve partial-write receipts and do not delete existing library data automatically. Report the local output paths, accepted counts and separate export status.
